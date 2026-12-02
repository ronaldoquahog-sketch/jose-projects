"""Busca de preços (Yahoo Finance via yfinance — grátis, sem chave).

Os dados do Yahoo são bons para estudar e simular, mas podem ter atraso de
alguns minutos e diferir um pouco do preço da sua corretora.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

import pandas as pd
import yfinance as yf


def _normalize(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        raise RuntimeError("Sem dados retornados pelo Yahoo Finance")
    df = df.rename(columns=str.lower)[["open", "high", "low", "close"]].dropna()
    if df.index.tz is None:
        df.index = df.index.tz_localize("UTC")
    else:
        df.index = df.index.tz_convert("UTC")
    return df


def fetch_candles_sync(ticker: str, interval: str = "1h", period: str = "60d") -> pd.DataFrame:
    return _normalize(yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=False))


async def fetch_candles(ticker: str, interval: str = "1h", period: str = "60d") -> pd.DataFrame:
    return await asyncio.to_thread(fetch_candles_sync, ticker, interval, period)


async def recent_bars(ticker: str) -> pd.DataFrame:
    """Candles de 5 minutos do último dia (para preço atual e checar stop/alvo)."""
    return await fetch_candles(ticker, interval="5m", period="2d")


async def last_price(ticker: str) -> float:
    bars = await recent_bars(ticker)
    return float(bars["close"].iloc[-1])


def market_open(now: datetime | None = None) -> bool:
    """Forex funciona 24h de domingo ~21h UTC até sexta ~21h UTC."""
    now = now or datetime.now(timezone.utc)
    wd, h = now.weekday(), now.hour  # segunda=0 ... domingo=6
    if wd == 5:
        return False
    if wd == 4 and h >= 21:
        return False
    if wd == 6 and h < 21:
        return False
    return True
