"""Corretora SIMULADA (paper trading): nenhuma ordem real é enviada.

Guarda saldo, posições e histórico num arquivo JSON. Simula o spread
(custo da corretora) para o resultado ficar mais perto da realidade.
"""
from __future__ import annotations

import json
import math
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .config import INSTRUMENTS, Instrument


def to_usd(amount_quote: float, inst: Instrument, price: float) -> float:
    """Converte um valor na moeda de cotação (ex: JPY) para dólares."""
    if inst.quote == "USD":
        return amount_quote
    if inst.base == "USD":
        return amount_quote / price
    raise ValueError(f"Conversão para USD não suportada para {inst.symbol}")


def position_size(balance: float, risk_pct: float, stop_distance: float, inst: Instrument, price: float) -> float:
    """Lotes para que, se bater no stop, a perda seja ~risk_pct do saldo."""
    risk_usd = balance * risk_pct
    loss_per_lot = to_usd(stop_distance * inst.contract_size, inst, price)
    if loss_per_lot <= 0:
        return 0.01
    lots = math.floor(risk_usd / loss_per_lot * 100) / 100
    return max(0.01, lots)


@dataclass
class Position:
    id: str
    symbol: str
    direction: str
    lots: float
    entry: float
    stop: float
    target: float
    opened_at: str
    signal_id: str | None = None
    exit: float | None = None
    closed_at: str | None = None
    reason: str | None = None
    pnl_usd: float | None = None


class JsonStore:
    def __init__(self, path: Path):
        self.path = path
        self.lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def load(self) -> dict:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))

    def save(self, data: dict) -> None:
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(self.path)


class PaperBroker:
    mode = "SIMULADO"

    def __init__(self, store: JsonStore, starting_balance: float):
        self.store = store
        data = store.load()
        self.state = {
            "balance": data.get("balance", starting_balance),
            "starting_balance": data.get("starting_balance", starting_balance),
            "open": data.get("open", []),
            "history": data.get("history", []),
            "signals": data.get("signals", {}),
            "last_signal": data.get("last_signal", {}),
            "paused": data.get("paused", False),
        }
        self._save()

    # ---------- persistência ----------
    def _save(self) -> None:
        self.store.save(self.state)

    @property
    def balance(self) -> float:
        return self.state["balance"]

    def open_positions(self) -> list[Position]:
        return [Position(**p) for p in self.state["open"]]

    def history(self) -> list[Position]:
        return [Position(**p) for p in self.state["history"]]

    # ---------- ordens ----------
    def open(self, inst: Instrument, direction: str, mid_price: float, stop: float, target: float,
             lots: float, signal_id: str | None = None) -> Position:
        half_spread = inst.spread_pips * inst.pip / 2
        entry = mid_price + half_spread if direction == "buy" else mid_price - half_spread
        pos = Position(
            id=uuid.uuid4().hex[:6],
            symbol=inst.symbol,
            direction=direction,
            lots=lots,
            entry=round(entry, inst.digits),
            stop=stop,
            target=target,
            opened_at=datetime.now(timezone.utc).isoformat(),
            signal_id=signal_id,
        )
        self.state["open"].append(asdict(pos))
        self._save()
        return pos

    def pnl(self, pos: Position, exit_price: float) -> float:
        inst = INSTRUMENTS[pos.symbol]
        sign = 1 if pos.direction == "buy" else -1
        return to_usd((exit_price - pos.entry) * sign * pos.lots * inst.contract_size, inst, exit_price)

    def close(self, pos_id: str, mid_price: float | None = None, reason: str = "manual",
              exit_price: float | None = None) -> Position | None:
        raw = next((p for p in self.state["open"] if p["id"] == pos_id), None)
        if raw is None:
            return None
        pos = Position(**raw)
        inst = INSTRUMENTS[pos.symbol]
        if exit_price is None:
            half_spread = inst.spread_pips * inst.pip / 2
            exit_price = mid_price - half_spread if pos.direction == "buy" else mid_price + half_spread
        pos.exit = round(exit_price, inst.digits)
        pos.pnl_usd = round(self.pnl(pos, pos.exit), 2)
        pos.closed_at = datetime.now(timezone.utc).isoformat()
        pos.reason = reason
        self.state["open"] = [p for p in self.state["open"] if p["id"] != pos_id]
        self.state["history"].append(asdict(pos))
        self.state["balance"] = round(self.state["balance"] + pos.pnl_usd, 2)
        self._save()
        return pos

    def check_stops(self, symbol: str, bars: pd.DataFrame) -> list[Position]:
        """Fecha posições que bateram stop ou alvo, olhando máximas/mínimas dos candles.

        Se stop e alvo caírem no mesmo candle, assume o pior caso (stop).
        """
        closed = []
        for pos in self.open_positions():
            if pos.symbol != symbol:
                continue
            opened = pd.Timestamp(pos.opened_at)
            # só candles que começaram depois da abertura (evita contar preço de antes da entrada)
            after = bars[bars.index >= opened.ceil("5min")]
            for _, bar in after.iterrows():
                if pos.direction == "buy":
                    hit_stop, hit_target = bar["low"] <= pos.stop, bar["high"] >= pos.target
                else:
                    hit_stop, hit_target = bar["high"] >= pos.stop, bar["low"] <= pos.target
                if hit_stop:
                    closed.append(self.close(pos.id, reason="stop", exit_price=pos.stop))
                    break
                if hit_target:
                    closed.append(self.close(pos.id, reason="alvo", exit_price=pos.target))
                    break
        return closed

    # ---------- sinais e estado do bot ----------
    def save_signal(self, signal_id: str, data: dict) -> None:
        self.state["signals"][signal_id] = data
        # guarda só os 200 sinais mais recentes
        if len(self.state["signals"]) > 200:
            for k in list(self.state["signals"])[:-200]:
                del self.state["signals"][k]
        self._save()

    def get_signal(self, signal_id: str) -> dict | None:
        return self.state["signals"].get(signal_id)

    def mark_signal(self, signal_id: str, status: str) -> None:
        if signal_id in self.state["signals"]:
            self.state["signals"][signal_id]["status"] = status
            self._save()

    def set_last_signal(self, symbol: str, direction: str) -> None:
        self.state["last_signal"][symbol] = {"direction": direction, "at": datetime.now(timezone.utc).isoformat()}
        self._save()

    def last_signal(self, symbol: str) -> dict | None:
        return self.state["last_signal"].get(symbol)

    def set_paused(self, paused: bool) -> None:
        self.state["paused"] = paused
        self._save()

    @property
    def paused(self) -> bool:
        return self.state["paused"]
