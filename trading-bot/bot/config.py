"""Configurações do bot, lidas do arquivo .env."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Instrument:
    symbol: str          # nome interno, ex: EURUSD
    name: str            # nome bonito, ex: EUR/USD
    yahoo: str           # ticker no Yahoo Finance (fonte dos preços)
    pip: float           # tamanho de 1 pip
    contract_size: int   # unidades em 1 lote padrão
    base: str
    quote: str
    digits: int          # casas decimais do preço
    spread_pips: float   # spread típico, usado na simulação
    description: str = ""


INSTRUMENTS: dict[str, Instrument] = {
    "EURUSD": Instrument("EURUSD", "EUR/USD", "EURUSD=X", 0.0001, 100_000, "EUR", "USD", 5, 1.0, "Euro x Dólar"),
    "GBPUSD": Instrument("GBPUSD", "GBP/USD", "GBPUSD=X", 0.0001, 100_000, "GBP", "USD", 5, 1.5, "Libra x Dólar"),
    "AUDUSD": Instrument("AUDUSD", "AUD/USD", "AUDUSD=X", 0.0001, 100_000, "AUD", "USD", 5, 1.2, "Dólar australiano x Dólar"),
    "USDJPY": Instrument("USDJPY", "USD/JPY", "USDJPY=X", 0.01, 100_000, "USD", "JPY", 3, 1.2, "Dólar x Iene"),
    "USDCAD": Instrument("USDCAD", "USD/CAD", "USDCAD=X", 0.0001, 100_000, "USD", "CAD", 5, 1.8, "Dólar x Dólar canadense"),
    # Ouro: o Yahoo não tem XAU/USD à vista confiável, então usamos o futuro (GC=F),
    # que anda praticamente junto com o preço à vista.
    "XAUUSD": Instrument("XAUUSD", "XAU/USD (Ouro)", "GC=F", 0.1, 100, "XAU", "USD", 2, 3.0, "Ouro x Dólar"),
}


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "sim", "yes", "on"}


def _chat_ids() -> set[int]:
    raw = os.getenv("TELEGRAM_CHAT_ID", "")
    return {int(x) for x in raw.replace(" ", "").split(",") if x}


@dataclass(frozen=True)
class Settings:
    telegram_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    allowed_chat_ids: set[int] = field(default_factory=_chat_ids)
    symbols: tuple[str, ...] = tuple(
        s.strip().upper() for s in os.getenv("SYMBOLS", "EURUSD,GBPUSD,USDJPY,XAUUSD").split(",") if s.strip()
    )
    scan_interval_min: int = int(os.getenv("SCAN_INTERVAL_MIN", "15"))
    min_score: int = int(os.getenv("MIN_SCORE", "60"))
    risk_per_trade: float = float(os.getenv("RISK_PER_TRADE", "0.01"))
    paper_balance: float = float(os.getenv("PAPER_BALANCE", "10000"))
    signal_ttl_min: int = int(os.getenv("SIGNAL_TTL_MIN", "60"))
    cooldown_hours: float = float(os.getenv("COOLDOWN_HOURS", "4"))
    max_open_positions: int = int(os.getenv("MAX_OPEN_POSITIONS", "3"))
    ai_enabled: bool = _bool("AI_ENABLED", True)
    claude_model: str = os.getenv("CLAUDE_MODEL", "claude-opus-5-5")
    data_dir: Path = Path(os.getenv("DATA_DIR", "data"))

    def instruments(self) -> list[Instrument]:
        unknown = [s for s in self.symbols if s not in INSTRUMENTS]
        if unknown:
            raise ValueError(f"Símbolos desconhecidos em SYMBOLS: {unknown}. Disponíveis: {list(INSTRUMENTS)}")
        return [INSTRUMENTS[s] for s in self.symbols]


settings = Settings()
