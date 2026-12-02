"""Ponto de entrada.

  python main.py              → liga o bot do Telegram
  python main.py --teste      → procura oportunidades uma vez e mostra no terminal (sem Telegram)
  python main.py --backtest   → testa a estratégia nos últimos ~2 anos
"""
from __future__ import annotations

import argparse
import asyncio
import logging
import re
import sys

from bot.config import settings


def _plain(html: str) -> str:
    return re.sub(r"<[^>]+>", "", html)


async def teste() -> None:
    from bot import ai_analyst, market_data
    from bot.broker import position_size
    from bot.messages import signal_message
    from bot.strategy import analyze

    for inst in settings.instruments():
        df = await market_data.fetch_candles(inst.yahoo)
        setup = analyze(df, inst)
        if setup is None:
            print(f"{inst.name}: sem oportunidade agora")
            continue
        ai = await ai_analyst.review(setup, inst)
        lots = position_size(settings.paper_balance, settings.risk_per_trade, setup.stop_distance, inst, setup.price)
        print("=" * 60)
        print(_plain(signal_message(setup, inst, ai, lots, settings.paper_balance, settings.risk_per_trade,
                                    settings.signal_ttl_min, "TESTE")))
        if setup.score < settings.min_score:
            print(f"(força {setup.score} < MIN_SCORE {settings.min_score}: o bot NÃO mandaria esse)")


def backtest() -> None:
    from bot import backtest as bt
    from bot.market_data import fetch_candles_sync

    print(f"Backtest com força mínima {settings.min_score} (stop 1,5 ATR / alvo 3 ATR, com spread)\n")
    for inst in settings.instruments():
        df = fetch_candles_sync(inst.yahoo, interval="1h", period="730d")
        r = bt.run(df, inst, settings.min_score)
        print(f"{inst.name:16} {r['from']:%d/%m/%Y}–{r['to']:%d/%m/%Y}  trades: {r['trades']:3}  "
              f"acertos: {r['win_rate']*100:5.1f}%  resultado: {r['total_r']:+6.1f}R  (média {r['avg_r']:+.2f}R/trade)")
    print("\n1R = o valor arriscado por trade. Com risco de 1% do saldo, +10R ≈ +10% (sem juros compostos).")
    print("Precisa de ~34% de acertos só para empatar (alvo = 2x o stop, menos o spread).")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--teste", action="store_true")
    parser.add_argument("--backtest", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(format="%(asctime)s %(levelname)s %(name)s: %(message)s", level=logging.INFO)
    logging.getLogger("httpx").setLevel(logging.WARNING)

    if args.teste:
        asyncio.run(teste())
        return
    if args.backtest:
        backtest()
        return

    if not settings.telegram_token:
        sys.exit("Falta TELEGRAM_BOT_TOKEN no arquivo .env (veja o README).")
    if not settings.allowed_chat_ids:
        print("⚠️  TELEGRAM_CHAT_ID vazio: mande /start pro bot, ele responde seu chat id; "
              "coloque no .env e reinicie.")
    from bot.telegram_bot import build_app

    build_app().run_polling()


if __name__ == "__main__":
    main()
