"""Bot do Telegram: manda oportunidades com botões Comprar / Vender / Ignorar."""
from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps

import pandas as pd
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ParseMode
from telegram.error import BadRequest
from telegram.ext import Application, CallbackQueryHandler, CommandHandler, ContextTypes

from . import ai_analyst, market_data
from .broker import JsonStore, PaperBroker, position_size
from .config import INSTRUMENTS, settings
from .messages import DIR_PT, closed_message, fmt, position_line, signal_message, stats_message
from .strategy import Setup, analyze, levels

log = logging.getLogger(__name__)

broker = PaperBroker(JsonStore(settings.data_dir / "state.json"), settings.paper_balance)

DISCLAIMER = (
    "⚠️ <b>Importante:</b> a maioria das pessoas perde dinheiro com Forex/CFD "
    "(nas corretoras europeias, cerca de 70-80% das contas de varejo). "
    "Este bot começa em <b>modo simulado</b>: nenhuma ordem real é enviada. "
    "Use por algumas semanas e veja os números em /saldo antes de pensar em dinheiro de verdade."
)

HELP = (
    "<b>Comandos</b>\n"
    "/scan – procurar oportunidades agora\n"
    "/posicoes – ver posições abertas (com botão de fechar)\n"
    "/saldo – saldo e estatísticas da conta simulada\n"
    "/historico – últimos trades fechados\n"
    "/pausar – parar de mandar sinais\n"
    "/retomar – voltar a mandar sinais\n"
    "/ajuda – esta mensagem\n\n"
    f"O bot procura oportunidades a cada {settings.scan_interval_min} min em: "
    + ", ".join(INSTRUMENTS[s].name for s in settings.symbols)
)


# ---------------------------------------------------------------- segurança
def authorized(func):
    """Só responde aos chats configurados em TELEGRAM_CHAT_ID (os botões abrem trades!)."""
    @wraps(func)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        chat = update.effective_chat
        if chat is None or chat.id not in settings.allowed_chat_ids:
            if update.callback_query:
                await update.callback_query.answer("Não autorizado", show_alert=True)
            elif update.message:
                await update.message.reply_text(
                    f"Este bot é privado. Seu chat id é <code>{chat.id if chat else '?'}</code>.\n"
                    "Se você é o dono, coloque esse número em TELEGRAM_CHAT_ID no arquivo .env e reinicie.",
                    parse_mode=ParseMode.HTML,
                )
            return None
        return await func(update, context)
    return wrapper


# ---------------------------------------------------------------- varredura
def _drop_open_candle(df: pd.DataFrame) -> pd.DataFrame:
    """Remove o candle de 1h que ainda não fechou (analisa só candles completos)."""
    if df.index[-1] + timedelta(hours=1) > datetime.now(timezone.utc):
        return df.iloc[:-1]
    return df


def _in_cooldown(symbol: str, direction: str) -> bool:
    last = broker.last_signal(symbol)
    if not last or last["direction"] != direction:
        return False
    return datetime.now(timezone.utc) - datetime.fromisoformat(last["at"]) < timedelta(hours=settings.cooldown_hours)


async def find_setups() -> list[Setup]:
    setups = []
    open_symbols = {p.symbol for p in broker.open_positions()}
    for inst in settings.instruments():
        try:
            df = _drop_open_candle(await market_data.fetch_candles(inst.yahoo))
        except Exception as e:  # rede, Yahoo fora do ar etc.
            log.warning("Falha ao buscar %s: %s", inst.symbol, e)
            continue
        setup = analyze(df, inst)
        if setup is None:
            continue
        log.info("%s: sinal %s força %d", inst.symbol, setup.direction, setup.score)
        if setup.score < settings.min_score or inst.symbol in open_symbols or _in_cooldown(inst.symbol, setup.direction):
            continue
        setups.append(setup)
    return setups


def _keyboard(signal_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("🟢 Comprar", callback_data=f"t|buy|{signal_id}"),
         InlineKeyboardButton("🔴 Vender", callback_data=f"t|sell|{signal_id}")],
        [InlineKeyboardButton("⏭️ Ignorar", callback_data=f"t|skip|{signal_id}")],
    ])


async def send_signal(context: ContextTypes.DEFAULT_TYPE, setup: Setup) -> None:
    inst = INSTRUMENTS[setup.symbol]
    ai = await ai_analyst.review(setup, inst)
    lots = position_size(broker.balance, settings.risk_per_trade, setup.stop_distance, inst, setup.price)
    text = signal_message(setup, inst, ai, lots, broker.balance, settings.risk_per_trade,
                          settings.signal_ttl_min, broker.mode)
    signal_id = uuid.uuid4().hex[:10]
    messages = []
    for chat_id in settings.allowed_chat_ids:
        msg = await context.bot.send_message(chat_id, text, parse_mode=ParseMode.HTML, reply_markup=_keyboard(signal_id))
        messages.append([chat_id, msg.message_id])
    broker.save_signal(signal_id, {
        "setup": setup.to_dict(), "ai": ai, "status": "pending", "messages": messages,
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=settings.signal_ttl_min)).isoformat(),
    })
    broker.set_last_signal(setup.symbol, setup.direction)


async def scan(context: ContextTypes.DEFAULT_TYPE) -> int:
    if len(broker.open_positions()) >= settings.max_open_positions:
        log.info("Limite de posições abertas atingido; pulando varredura")
        return 0
    setups = await find_setups()
    for s in setups:
        await send_signal(context, s)
    return len(setups)


async def scan_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    if broker.paused or not market_data.market_open():
        return
    try:
        await scan(context)
    except Exception:
        log.exception("Erro na varredura")


# ---------------------------------------------------------------- monitor de posições
async def monitor_job(context: ContextTypes.DEFAULT_TYPE) -> None:
    # 1) stop / alvo das posições simuladas
    for symbol in {p.symbol for p in broker.open_positions()}:
        try:
            bars = await market_data.recent_bars(INSTRUMENTS[symbol].yahoo)
        except Exception as e:
            log.warning("Falha ao buscar preço de %s: %s", symbol, e)
            continue
        for pos in broker.check_stops(symbol, bars):
            for chat_id in settings.allowed_chat_ids:
                await context.bot.send_message(chat_id, closed_message(pos), parse_mode=ParseMode.HTML)

    # 2) sinais vencidos: tira os botões
    now = datetime.now(timezone.utc)
    for sid, sig in list(broker.state["signals"].items()):
        if sig["status"] == "pending" and datetime.fromisoformat(sig["expires_at"]) < now:
            broker.mark_signal(sid, "expired")
            for chat_id, message_id in sig.get("messages", []):
                try:
                    await context.bot.edit_message_reply_markup(chat_id, message_id, reply_markup=None)
                    await context.bot.send_message(chat_id, "⌛ Sinal expirado.", reply_to_message_id=message_id)
                except BadRequest:
                    pass


# ---------------------------------------------------------------- botões
async def _append_and_close(query, extra: str) -> None:
    try:
        await query.edit_message_text(query.message.text_html + "\n\n" + extra, parse_mode=ParseMode.HTML,
                                      reply_markup=None)
    except BadRequest:
        await query.message.reply_text(extra, parse_mode=ParseMode.HTML)


@authorized
async def on_trade_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    _, action, signal_id = query.data.split("|")
    sig = broker.get_signal(signal_id)
    if sig is None or sig["status"] != "pending":
        await query.answer("Esse sinal já foi usado ou expirou.", show_alert=True)
        return
    if datetime.fromisoformat(sig["expires_at"]) < datetime.now(timezone.utc):
        broker.mark_signal(signal_id, "expired")
        await query.answer("Sinal expirado.", show_alert=True)
        await _append_and_close(query, "⌛ <i>Sinal expirado.</i>")
        return
    if action == "skip":
        broker.mark_signal(signal_id, "skipped")
        await query.answer("Ignorado")
        await _append_and_close(query, "⏭️ <i>Você ignorou este sinal.</i>")
        return

    await query.answer("Executando…")
    setup = Setup.from_dict(sig["setup"])
    inst = INSTRUMENTS[setup.symbol]
    if len(broker.open_positions()) >= settings.max_open_positions:
        await query.message.reply_text(f"Você já tem {settings.max_open_positions} posições abertas (limite). Feche alguma em /posicoes.")
        return
    try:
        price = await market_data.last_price(inst.yahoo)
    except Exception as e:
        await query.message.reply_text(f"Não consegui pegar o preço atual ({e}). Tente de novo.")
        return
    if abs(price - setup.price) > setup.atr:
        broker.mark_signal(signal_id, "stale")
        await _append_and_close(query, f"🚫 <i>O preço já andou demais desde o sinal (agora {fmt(price, inst)}). "
                                       "Sinal cancelado para sua segurança.</i>")
        return

    stop, target = levels(action, price, setup.stop_distance, setup.target_distance)
    stop, target = round(stop, inst.digits), round(target, inst.digits)
    lots = position_size(broker.balance, settings.risk_per_trade, setup.stop_distance, inst, price)
    pos = broker.open(inst, action, price, stop, target, lots, signal_id)
    broker.mark_signal(signal_id, f"executed_{action}")

    contra = " <i>(você foi contra o sinal técnico)</i>" if action != setup.direction else ""
    await _append_and_close(
        query,
        f"✅ <b>{DIR_PT[action]} executada</b> ({broker.mode}){contra}\n"
        f"{lots:.2f} lote @ {fmt(pos.entry, inst)} · stop {fmt(stop, inst)} · alvo {fmt(target, inst)}\n"
        f"ID da posição: <code>{pos.id}</code> — acompanhe em /posicoes",
    )


@authorized
async def on_close_button(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    pos_id = query.data.split("|")[1]
    pos = next((p for p in broker.open_positions() if p.id == pos_id), None)
    if pos is None:
        await query.answer("Essa posição já foi fechada.", show_alert=True)
        return
    await query.answer("Fechando…")
    try:
        price = await market_data.last_price(INSTRUMENTS[pos.symbol].yahoo)
    except Exception as e:
        await query.message.reply_text(f"Não consegui pegar o preço atual ({e}).")
        return
    closed = broker.close(pos_id, mid_price=price, reason="manual")
    await query.message.reply_text(closed_message(closed), parse_mode=ParseMode.HTML)


# ---------------------------------------------------------------- comandos
@authorized
async def cmd_start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        f"👋 Bora fazer trading junto!\n\n{DISCLAIMER}\n\n{HELP}", parse_mode=ParseMode.HTML
    )


@authorized
async def cmd_help(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP, parse_mode=ParseMode.HTML)


@authorized
async def cmd_scan(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("🔎 Procurando oportunidades…")
    if not market_data.market_open():
        await update.message.reply_text("O mercado de Forex está fechado agora (fim de semana). Analisando mesmo assim…")
    n = await scan(context)
    if n == 0:
        await update.message.reply_text(
            "Nenhuma oportunidade boa agora. Isso é normal — a estratégia é seletiva de propósito. "
            "Eu te aviso quando aparecer uma."
        )


@authorized
async def cmd_positions(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    positions = broker.open_positions()
    if not positions:
        await update.message.reply_text("Nenhuma posição aberta.")
        return
    for p in positions:
        current = pnl = None
        try:
            current = await market_data.last_price(INSTRUMENTS[p.symbol].yahoo)
            pnl = broker.pnl(p, current)
        except Exception:
            pass
        kb = InlineKeyboardMarkup([[InlineKeyboardButton("✋ Fechar agora", callback_data=f"c|{p.id}")]])
        await update.message.reply_text(position_line(p, current, pnl), parse_mode=ParseMode.HTML, reply_markup=kb)


@authorized
async def cmd_balance(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        stats_message(broker.history(), broker.balance, broker.state["starting_balance"]), parse_mode=ParseMode.HTML
    )


@authorized
async def cmd_history(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    hist = broker.history()[-10:]
    if not hist:
        await update.message.reply_text("Nenhum trade fechado ainda.")
        return
    await update.message.reply_text("\n\n".join(closed_message(p) for p in reversed(hist)), parse_mode=ParseMode.HTML)


@authorized
async def cmd_pause(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    broker.set_paused(True)
    await update.message.reply_text("⏸️ Sinais pausados. As posições abertas continuam sendo acompanhadas. /retomar para voltar.")


@authorized
async def cmd_resume(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    broker.set_paused(False)
    await update.message.reply_text("▶️ Sinais retomados.")


def build_app() -> Application:
    app = Application.builder().token(settings.telegram_token).build()
    app.add_handler(CommandHandler("start", cmd_start))
    app.add_handler(CommandHandler(["ajuda", "help"], cmd_help))
    app.add_handler(CommandHandler("scan", cmd_scan))
    app.add_handler(CommandHandler("posicoes", cmd_positions))
    app.add_handler(CommandHandler("saldo", cmd_balance))
    app.add_handler(CommandHandler("historico", cmd_history))
    app.add_handler(CommandHandler("pausar", cmd_pause))
    app.add_handler(CommandHandler("retomar", cmd_resume))
    app.add_handler(CallbackQueryHandler(on_trade_button, pattern=r"^t\|"))
    app.add_handler(CallbackQueryHandler(on_close_button, pattern=r"^c\|"))
    app.job_queue.run_repeating(scan_job, interval=settings.scan_interval_min * 60, first=15)
    app.job_queue.run_repeating(monitor_job, interval=60, first=30)
    return app
