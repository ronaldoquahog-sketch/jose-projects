"""Estratégia: seguir a tendência e entrar no fim de uma correção (pullback).

Regras (candles de 1 hora):
  COMPRA quando:
    - tendência de alta: EMA50 > EMA200 e preço acima da EMA200
    - houve correção recente: RSI caiu abaixo de 45 nos últimos 6 candles
    - a correção acabou: RSI voltou a subir (> 45) e o preço fechou acima da EMA20
    - não está esticado demais: RSI < 70
  VENDA é o espelho disso.

Stop = 1,5 x ATR | Alvo = 3 x ATR  →  risco/retorno de 1 para 2.
A "força" do sinal (0-100) soma confirmações extras; cada uma vira um pró ou contra.

Isso NÃO é garantia de lucro. É um filtro para separar momentos "menos ruins"
de entrar, e é por isso que você sempre decide no botão.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

import pandas as pd

from .config import Instrument
from .indicators import adx, atr, ema, macd, rsi

STOP_ATR = 1.5
TARGET_ATR = 3.0


@dataclass
class Setup:
    symbol: str
    name: str
    direction: str            # "buy" ou "sell"
    price: float
    stop: float
    target: float
    score: int
    atr: float
    pros: list[str] = field(default_factory=list)
    cons: list[str] = field(default_factory=list)
    indicators: dict = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    @property
    def stop_distance(self) -> float:
        return abs(self.price - self.stop)

    @property
    def target_distance(self) -> float:
        return abs(self.target - self.price)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, d: dict) -> "Setup":
        return cls(**d)


def levels(direction: str, price: float, stop_dist: float, target_dist: float) -> tuple[float, float]:
    if direction == "buy":
        return price - stop_dist, price + target_dist
    return price + stop_dist, price - target_dist


def _session_notes(now: datetime, inst: Instrument) -> list[str]:
    cons = []
    if now.weekday() == 4 and now.hour >= 17:
        cons.append("Sexta à tarde: risco de o preço 'pular' na abertura de domingo (gap)")
    if (now.hour >= 21 or now.hour < 6) and inst.symbol != "USDJPY":
        cons.append("Horário de baixa liquidez (sessão asiática): spread maior e movimentos falsos")
    return cons


def analyze(df: pd.DataFrame, inst: Instrument, now: datetime | None = None) -> Setup | None:
    """Analisa candles de 1h e devolve um Setup se houver oportunidade."""
    now = now or datetime.now(timezone.utc)
    if len(df) < 220:
        return None

    close = df["close"]
    e20, e50, e200 = ema(close, 20), ema(close, 50), ema(close, 200)
    r = rsi(close)
    a = atr(df)
    m = macd(close)
    x = adx(df)

    i = -1
    price = float(close.iloc[i])
    rsi_now, rsi_prev = float(r.iloc[i]), float(r.iloc[i - 1])
    atr_now = float(a.iloc[i])
    atr_avg = float(a.iloc[-50:].mean())
    adx_now = float(x.iloc[i])
    hist_now, hist_prev = float(m["hist"].iloc[i]), float(m["hist"].iloc[i - 1])
    recent_rsi = r.iloc[-6:]

    up_trend = e50.iloc[i] > e200.iloc[i] and price > e200.iloc[i]
    down_trend = e50.iloc[i] < e200.iloc[i] and price < e200.iloc[i]

    direction = None
    if up_trend and recent_rsi.min() < 45 and rsi_now > 45 and rsi_now > rsi_prev and price > e20.iloc[i] and rsi_now < 70:
        direction = "buy"
    elif down_trend and recent_rsi.max() > 55 and rsi_now < 55 and rsi_now < rsi_prev and price < e20.iloc[i] and rsi_now > 30:
        direction = "sell"
    if direction is None:
        return None

    buy = direction == "buy"
    pros: list[str] = []
    cons: list[str] = []
    score = 40
    pros.append(
        "Tendência de alta no gráfico de 1h (média de 50 acima da de 200)" if buy
        else "Tendência de baixa no gráfico de 1h (média de 50 abaixo da de 200)"
    )
    pros.append(
        "Preço corrigiu e voltou a subir: entrada 'a favor da maré' depois de um respiro" if buy
        else "Preço subiu um pouco e voltou a cair: entrada 'a favor da maré' depois de um respiro"
    )

    # Confirmação do MACD (força do movimento)
    macd_ok = (hist_now > 0 and hist_now > hist_prev) if buy else (hist_now < 0 and hist_now < hist_prev)
    if macd_ok:
        score += 15
        pros.append("MACD confirma: o impulso está acelerando na direção do trade")
    else:
        cons.append("MACD ainda não confirmou o novo impulso")

    # Força da tendência (ADX)
    if adx_now >= 30:
        score += 20
        pros.append(f"Tendência forte (ADX {adx_now:.0f})")
    elif adx_now >= 20:
        score += 15
        pros.append(f"Tendência com força razoável (ADX {adx_now:.0f})")
    else:
        cons.append(f"Tendência fraca (ADX {adx_now:.0f}): mercado pode estar andando de lado")

    # Alinhamento das médias curtas
    if (e20.iloc[i] > e50.iloc[i]) if buy else (e20.iloc[i] < e50.iloc[i]):
        score += 10
        pros.append("Médias de curto prazo alinhadas com a tendência")

    # Tendência maior (gráfico de 4h)
    df4 = df.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    if len(df4) > 60:
        e50_4h = ema(df4["close"], 50)
        slope_up = e50_4h.iloc[-1] > e50_4h.iloc[-4]
        if slope_up == buy:
            score += 10
            pros.append("Gráfico de 4h aponta para o mesmo lado")
        else:
            score -= 10
            cons.append("Gráfico de 4h aponta para o lado contrário")

    # Volatilidade
    if atr_now > 1.5 * atr_avg:
        score -= 10
        cons.append("Volatilidade acima do normal: o preço pode bater no stop por ruído")

    # RSI esticado
    if (rsi_now > 62) if buy else (rsi_now < 38):
        cons.append(f"RSI em {rsi_now:.0f}: pouco espaço antes de ficar 'esticado'")

    stop, target = levels(direction, price, STOP_ATR * atr_now, TARGET_ATR * atr_now)

    # Resistência / suporte recentes no caminho do alvo
    swing_high = float(df["high"].iloc[-48:].max())
    swing_low = float(df["low"].iloc[-48:].min())
    if buy and swing_high < target:
        score -= 5
        cons.append(f"Máxima das últimas 48h ({swing_high:.{inst.digits}f}) fica antes do alvo: pode travar ali")
    if not buy and swing_low > target:
        score -= 5
        cons.append(f"Mínima das últimas 48h ({swing_low:.{inst.digits}f}) fica antes do alvo: pode travar ali")

    cons.extend(_session_notes(now, inst))
    cons.append("Notícias (juros, inflação, emprego nos EUA) podem mover o preço contra qualquer análise")

    return Setup(
        symbol=inst.symbol,
        name=inst.name,
        direction=direction,
        price=round(price, inst.digits),
        stop=round(stop, inst.digits),
        target=round(target, inst.digits),
        score=max(0, min(100, score)),
        atr=atr_now,
        pros=pros,
        cons=cons,
        indicators={
            "ema20": round(float(e20.iloc[i]), inst.digits),
            "ema50": round(float(e50.iloc[i]), inst.digits),
            "ema200": round(float(e200.iloc[i]), inst.digits),
            "rsi": round(rsi_now, 1),
            "adx": round(adx_now, 1),
            "macd_hist": float(hist_now),
            "atr": round(atr_now, inst.digits),
            "atr_media_50": round(atr_avg, inst.digits),
            "maxima_48h": swing_high,
            "minima_48h": swing_low,
            "variacao_24h_pct": round((price / float(close.iloc[-25]) - 1) * 100, 3),
        },
    )
