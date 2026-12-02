import asyncio
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import numpy as np
import pandas as pd
import pytest

from bot import backtest
from bot.broker import JsonStore, PaperBroker, position_size, to_usd
from bot.config import INSTRUMENTS
from bot.indicators import atr, rsi
from bot.messages import signal_message, stats_message
from bot.strategy import Setup, analyze

EURUSD = INSTRUMENTS["EURUSD"]
USDJPY = INSTRUMENTS["USDJPY"]


def synthetic(n=1500, drift=0.00002, seed=1, start=1.10):
    """Candles de 1h com tendência + ondas (gera correções)."""
    rng = np.random.default_rng(seed)
    t = np.arange(n)
    rets = drift + 0.0012 * np.sin(t / 9) / 9 + rng.normal(0, 0.0008, n)
    close = start * np.exp(np.cumsum(rets))
    open_ = np.r_[close[0], close[:-1]]
    spread = np.abs(rng.normal(0, 0.0006, n)) * close
    idx = pd.date_range("2025-01-01", periods=n, freq="1h", tz="UTC")
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) + spread,
                         "low": np.minimum(open_, close) - spread, "close": close}, index=idx)


def test_indicators_ranges():
    df = synthetic()
    r = rsi(df["close"])
    assert r.between(0, 100).all()
    assert (atr(df) > 0).iloc[1:].all()


@pytest.mark.parametrize("drift", [0.00004, -0.00004])
def test_strategy_signals_are_consistent(drift):
    df = synthetic(drift=drift)
    found = []
    for i in range(300, len(df), 3):
        s = analyze(df.iloc[: i + 1], EURUSD, now=df.index[i].to_pydatetime())
        if s:
            found.append(s)
    assert found, "a estratégia deveria achar algum sinal numa tendência com correções"
    for s in found:
        assert 0 <= s.score <= 100
        assert s.pros and s.cons
        if s.direction == "buy":
            assert s.stop < s.price < s.target
        else:
            assert s.target < s.price < s.stop
        assert abs(s.target_distance - 2 * s.stop_distance) <= 3.5 * 10 ** -EURUSD.digits  # arredondamento
    expected = "buy" if drift > 0 else "sell"
    assert sum(s.direction == expected for s in found) > len(found) / 2


def test_not_enough_data():
    assert analyze(synthetic(n=100), EURUSD) is None


def test_position_size_and_conversion():
    # risco 1% de 10.000 = $100; stop de 30 pips em 1 lote EURUSD = $300 → 0,33 lote
    assert position_size(10_000, 0.01, 0.0030, EURUSD, 1.10) == 0.33
    # USDJPY: 1 pip num lote = 1000 JPY ≈ $6,67 a 150
    assert to_usd(1000, USDJPY, 150.0) == pytest.approx(6.6667, rel=1e-3)
    assert position_size(10_000, 0.01, 10, EURUSD, 1.1) == 0.01  # nunca abaixo do mínimo


def make_broker(tmp_path):
    return PaperBroker(JsonStore(tmp_path / "s.json"), 10_000)


def bars(rows, start):
    idx = pd.date_range(start, periods=len(rows), freq="5min", tz="UTC")
    return pd.DataFrame(rows, columns=["open", "high", "low", "close"], index=idx)


def test_paper_broker_target_and_stop(tmp_path):
    b = make_broker(tmp_path)
    pos = b.open(EURUSD, "buy", 1.1000, 1.0970, 1.1060, 0.10)
    assert pos.entry == pytest.approx(1.10005)  # meio spread
    start = pd.Timestamp(pos.opened_at).ceil("5min")
    closed = b.check_stops("EURUSD", bars([[1.1, 1.1020, 1.0990, 1.101], [1.101, 1.1065, 1.1000, 1.106]], start))
    assert len(closed) == 1 and closed[0].reason == "alvo"
    assert closed[0].pnl_usd == pytest.approx((1.1060 - 1.10005) * 10_000, abs=0.01)
    assert b.balance == pytest.approx(10_000 + closed[0].pnl_usd)

    pos = b.open(USDJPY, "sell", 150.00, 150.50, 149.00, 0.10)
    start = pd.Timestamp(pos.opened_at).ceil("5min")
    # mesmo candle toca stop e alvo → assume o pior (stop)
    closed = b.check_stops("USDJPY", bars([[150, 150.6, 148.9, 150]], start))
    assert closed[0].reason == "stop" and closed[0].pnl_usd < 0
    # estado persiste em disco
    b2 = make_broker(tmp_path)
    assert len(b2.history()) == 2 and b2.balance == b.balance


def test_manual_close_and_stats(tmp_path):
    b = make_broker(tmp_path)
    pos = b.open(EURUSD, "sell", 1.1000, 1.1030, 1.0940, 0.5)
    closed = b.close(pos.id, mid_price=1.0980)
    assert closed.reason == "manual" and closed.pnl_usd > 0
    assert "Conta simulada" in stats_message(b.history(), b.balance, 10_000)


def sample_setup(direction="buy"):
    return Setup(symbol="EURUSD", name="EUR/USD", direction=direction, price=1.1, stop=1.097, target=1.106,
                 score=75, atr=0.002, pros=["a <b>"], cons=["c"], indicators={})


def test_signal_message_escapes_and_includes_ai():
    ai = {"resumo": "x & y", "pros": ["p1"], "contras": ["c1"], "opiniao": "aguardar",
          "confianca": "baixa", "justificativa": "j"}
    txt = signal_message(sample_setup(), EURUSD, ai, 0.33, 10_000, 0.01, 60, "SIMULADO")
    assert "x &amp; y" in txt and "Aguardar" in txt and "p1" in txt
    txt = signal_message(sample_setup(), EURUSD, None, 0.33, 10_000, 0.01, 60, "SIMULADO")
    assert "a &lt;b&gt;" in txt and "Opinião da IA" not in txt


def test_backtest_runs():
    r = backtest.run(synthetic(n=900, drift=0.00004), EURUSD, min_score=50, step=2)
    assert r["trades"] >= 0 and 0 <= r["win_rate"] <= 1


# --------------------------------------------------------------- fluxo dos botões no Telegram
def fake_update(data, chat_id=111):
    q = MagicMock()
    q.data = data
    q.answer = AsyncMock()
    q.edit_message_text = AsyncMock()
    q.message.text_html = "sinal"
    q.message.reply_text = AsyncMock()
    upd = MagicMock()
    upd.callback_query = q
    upd.effective_chat.id = chat_id
    return upd, q


def test_buy_button_opens_position_and_cannot_repeat():
    from bot import telegram_bot as tb

    setup = sample_setup("buy")
    tb.broker.save_signal("sig1", {
        "setup": setup.to_dict(), "ai": None, "status": "pending", "messages": [],
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
    })
    upd, q = fake_update("t|sell|sig1")
    with patch.object(tb.market_data, "last_price", AsyncMock(return_value=1.1005)):
        asyncio.run(tb.on_trade_button(upd, MagicMock()))
    pos = [p for p in tb.broker.open_positions() if p.signal_id == "sig1"]
    assert len(pos) == 1 and pos[0].direction == "sell"
    # vender: stop acima e alvo abaixo do preço, mesma distância do sinal
    assert pos[0].stop == pytest.approx(1.1035) and pos[0].target == pytest.approx(1.0945)
    assert "contra o sinal" in q.edit_message_text.call_args.args[0]

    upd2, q2 = fake_update("t|buy|sig1")
    asyncio.run(tb.on_trade_button(upd2, MagicMock()))
    assert "já foi usado" in q2.answer.call_args.args[0]


def test_stale_price_cancels_and_unauthorized_rejected():
    from bot import telegram_bot as tb

    tb.broker.save_signal("sig2", {
        "setup": sample_setup().to_dict(), "ai": None, "status": "pending", "messages": [],
        "expires_at": (datetime.now(timezone.utc) + timedelta(minutes=30)).isoformat(),
    })
    upd, q = fake_update("t|buy|sig2", chat_id=999)
    asyncio.run(tb.on_trade_button(upd, MagicMock()))
    assert q.answer.call_args.args[0] == "Não autorizado"

    upd, q = fake_update("t|buy|sig2")
    with patch.object(tb.market_data, "last_price", AsyncMock(return_value=1.11)):
        asyncio.run(tb.on_trade_button(upd, MagicMock()))
    assert tb.broker.get_signal("sig2")["status"] == "stale"


def test_market_hours():
    from bot.market_data import market_open
    assert not market_open(datetime(2026, 12, 5, 12, tzinfo=timezone.utc))   # sábado
    assert market_open(datetime(2026, 12, 2, 12, tzinfo=timezone.utc))       # quarta
    assert not market_open(datetime(2026, 12, 4, 22, tzinfo=timezone.utc))   # sexta à noite
