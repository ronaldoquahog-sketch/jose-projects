"""Textos das mensagens do Telegram (HTML)."""
from __future__ import annotations

from html import escape

from .broker import Position, to_usd
from .config import INSTRUMENTS, Instrument
from .strategy import Setup

DIR_PT = {"buy": "🟢 COMPRA", "sell": "🔴 VENDA"}
OPINIAO_PT = {"comprar": "🟢 Comprar", "vender": "🔴 Vender", "aguardar": "⏸️ Aguardar"}


def pips(distance: float, inst: Instrument) -> float:
    return distance / inst.pip


def fmt(price: float, inst: Instrument) -> str:
    return f"{price:.{inst.digits}f}"


def signal_message(setup: Setup, inst: Instrument, ai: dict | None, lots: float, balance: float,
                   risk_pct: float, ttl_min: int, mode: str) -> str:
    risk_usd = to_usd(setup.stop_distance * inst.contract_size * lots, inst, setup.price)
    reward_usd = to_usd(setup.target_distance * inst.contract_size * lots, inst, setup.price)
    bar = "█" * (setup.score // 10) + "░" * (10 - setup.score // 10)

    pros = ai["pros"] if ai else setup.pros
    cons = ai["contras"] if ai else setup.cons

    lines = [
        f"📊 <b>Oportunidade: {escape(inst.name)}</b>",
        f"Sinal técnico: <b>{DIR_PT[setup.direction]}</b>",
        f"Força: {bar} {setup.score}/100",
        "",
        f"💵 Preço: <code>{fmt(setup.price, inst)}</code>",
        f"🛑 Stop: <code>{fmt(setup.stop, inst)}</code> (−{pips(setup.stop_distance, inst):.0f} pips)",
        f"🎯 Alvo: <code>{fmt(setup.target, inst)}</code> (+{pips(setup.target_distance, inst):.0f} pips)",
        f"⚖️ Risco/retorno: 1 para 2",
        f"📦 Tamanho: <b>{lots:.2f} lote</b> → arrisca ~${risk_usd:,.2f} ({risk_pct*100:.1f}% de ${balance:,.0f}) "
        f"para ganhar ~${reward_usd:,.2f}",
    ]
    if ai:
        lines += ["", f"🧠 <i>{escape(ai['resumo'])}</i>"]
    lines += ["", "✅ <b>Prós</b>"] + [f"• {escape(p)}" for p in pros]
    lines += ["", "⚠️ <b>Contras</b>"] + [f"• {escape(c)}" for c in cons]
    if ai:
        lines += [
            "",
            f"🤖 <b>Opinião da IA:</b> {OPINIAO_PT.get(ai['opiniao'], ai['opiniao'])} "
            f"(confiança {escape(ai['confianca'])})",
            f"<i>{escape(ai['justificativa'])}</i>",
        ]
    lines += ["", f"⏱️ Válido por {ttl_min} min · Modo: <b>{mode}</b>", "A decisão é sua 👇"]
    return "\n".join(lines)


def position_line(p: Position, current: float | None = None, pnl: float | None = None) -> str:
    inst = INSTRUMENTS[p.symbol]
    s = (f"<code>{p.id}</code> {DIR_PT[p.direction]} {escape(inst.name)} {p.lots:.2f} lote @ {fmt(p.entry, inst)}"
         f"\n   stop {fmt(p.stop, inst)} · alvo {fmt(p.target, inst)}")
    if current is not None and pnl is not None:
        s += f"\n   agora {fmt(current, inst)} → <b>{'+' if pnl >= 0 else ''}${pnl:,.2f}</b>"
    return s


def closed_message(p: Position) -> str:
    inst = INSTRUMENTS[p.symbol]
    emoji = "🎯" if p.reason == "alvo" else "🛑" if p.reason == "stop" else "✋"
    motivo = {"alvo": "bateu no alvo", "stop": "bateu no stop", "manual": "fechada por você"}.get(p.reason, p.reason)
    sign = "+" if p.pnl_usd >= 0 else ""
    return (f"{emoji} <b>Posição {motivo}</b>\n"
            f"{DIR_PT[p.direction]} {escape(inst.name)} {p.lots:.2f} lote\n"
            f"Entrada {fmt(p.entry, inst)} → Saída {fmt(p.exit, inst)}\n"
            f"Resultado: <b>{sign}${p.pnl_usd:,.2f}</b>")


def stats_message(history: list[Position], balance: float, starting: float) -> str:
    n = len(history)
    wins = [p for p in history if p.pnl_usd > 0]
    total = sum(p.pnl_usd for p in history)
    gross_win = sum(p.pnl_usd for p in wins)
    gross_loss = -sum(p.pnl_usd for p in history if p.pnl_usd <= 0)
    lines = [
        "💼 <b>Conta simulada</b>",
        f"Saldo: <b>${balance:,.2f}</b> (início ${starting:,.2f}, {(balance/starting-1)*100:+.2f}%)",
        f"Trades fechados: {n}",
    ]
    if n:
        lines.append(f"Acertos: {len(wins)}/{n} ({len(wins)/n*100:.0f}%)")
        lines.append(f"Resultado total: {'+' if total >= 0 else ''}${total:,.2f}")
        if gross_loss > 0:
            lines.append(f"Fator de lucro: {gross_win/gross_loss:.2f} (acima de 1 = ganhando mais do que perdendo)")
    if n < 30:
        lines.append("\n<i>Com menos de ~30 trades o resultado ainda é muito sorte/azar. Continue testando.</i>")
    return "\n".join(lines)
