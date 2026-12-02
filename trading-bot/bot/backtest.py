"""Backtest: testa a estratégia no passado (até ~2 anos de candles de 1h).

Simula seguir TODO sinal acima da força mínima, com spread, e mostra quantos
deram certo. Serve para ter noção — resultado passado não garante futuro.
"""
from __future__ import annotations

import pandas as pd

from .config import Instrument
from .strategy import analyze


def run(df: pd.DataFrame, inst: Instrument, min_score: int, step: int = 1) -> dict:
    trades = []
    i = 220
    n = len(df)
    while i < n - 1:
        window = df.iloc[max(0, i - 600): i + 1]  # 600 candles bastam p/ aquecer a EMA200
        setup = analyze(window, inst, now=window.index[-1].to_pydatetime())
        if setup is None or setup.score < min_score:
            i += step
            continue
        spread = inst.spread_pips * inst.pip
        buy = setup.direction == "buy"
        result_r = None
        j = i + 1
        while j < n:
            bar = df.iloc[j]
            hit_stop = bar["low"] <= setup.stop if buy else bar["high"] >= setup.stop
            hit_target = bar["high"] >= setup.target if buy else bar["low"] <= setup.target
            if hit_stop:
                result_r = -1.0
                break
            if hit_target:
                result_r = 2.0
                break
            j += 1
        if result_r is None:
            break  # trade ainda aberto no fim dos dados
        result_r -= spread / setup.stop_distance  # custo do spread em "R"
        trades.append({"time": window.index[-1], "dir": setup.direction, "score": setup.score, "r": result_r})
        i = j + 1  # uma posição por vez

    total = len(trades)
    wins = sum(1 for t in trades if t["r"] > 0)
    total_r = sum(t["r"] for t in trades)
    return {
        "symbol": inst.symbol,
        "trades": total,
        "wins": wins,
        "win_rate": wins / total if total else 0.0,
        "total_r": total_r,
        "avg_r": total_r / total if total else 0.0,
        "from": df.index[0],
        "to": df.index[-1],
    }
