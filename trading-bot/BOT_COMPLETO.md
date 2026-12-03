# 🤖 Bot de Trading no Telegram: código completo

Este arquivo junta **tudo** do bot: o guia (README) e o código de cada arquivo.
Para montar o projeto, crie cada arquivo com o caminho indicado e cole o conteúdo do bloco embaixo dele.

## Estrutura de pastas

```
trading-bot/
├── README.md
├── requirements.txt
├── .env.example
├── .gitignore
├── main.py
├── bot/__init__.py
├── bot/config.py
├── bot/indicators.py
├── bot/market_data.py
├── bot/strategy.py
├── bot/ai_analyst.py
├── bot/broker.py
├── bot/messages.py
├── bot/telegram_bot.py
├── bot/backtest.py
├── tests/conftest.py
├── tests/test_bot.py
```

---

# Parte 1: Guia (README.md)

## 🤖 Bot de Trading no Telegram (Forex + Ouro) com IA

O bot fica de olho em moedas (EUR/USD, GBP/USD, USD/JPY…) e no ouro. Quando aparece uma
oportunidade, ele te manda no Telegram:

```
📊 Oportunidade: EUR/USD
Sinal técnico: 🟢 COMPRA
Força: ███████░░░ 75/100

💵 Preço: 1.08512
🛑 Stop: 1.08212 (−30 pips)
🎯 Alvo: 1.09112 (+60 pips)
⚖️ Risco/retorno: 1 para 2
📦 Tamanho: 0.33 lote → arrisca ~$99 (1% de $10,000) para ganhar ~$198

🧠 O euro está subindo há dias, deu uma respirada e voltou a subir…

✅ Prós
• Tendência de alta forte (ADX 31)
• …
⚠️ Contras
• Máxima recente fica antes do alvo: pode travar ali
• Notícias (juros, inflação, emprego nos EUA) podem mover o preço…

🤖 Opinião da IA: 🟢 Comprar (confiança média)

⏱️ Válido por 60 min · Modo: SIMULADO
[ 🟢 Comprar ] [ 🔴 Vender ]
[ ⏭️ Ignorar ]
```

Você aperta o botão e o bot abre a posição, acompanha e te avisa quando bate no **stop**
(perda limitada) ou no **alvo** (lucro).

---

### ⚠️ Leia antes

- **A maioria perde dinheiro com Forex.** As corretoras europeias são obrigadas a divulgar
  o percentual: em geral **70-80% das contas de varejo perdem dinheiro** com CFDs/Forex.
- **O bot começa em MODO SIMULADO** (paper trading). Nenhum dinheiro real está envolvido:
  ele simula saldo de $10.000, spread da corretora, stop e alvo.
- **No Brasil**, quase todas as corretoras de Forex são estrangeiras e **não são autorizadas
  pela CVM** a oferecer esse produto aqui. A CVM já multou e barrou várias. Se der problema,
  você não tem a quem recorrer no Brasil.
- **A ideia certa:** rodar no simulado por **4-8 semanas / 30+ trades**, olhar o `/saldo`
  e só então pensar se vale a pena com dinheiro real (pouco, e que você aceite perder).

---

### Como funciona

```
 Yahoo Finance ──► Estratégia técnica ──► Claude (IA) ──► Telegram ──► você aperta
 (preços 1h)       acha a oportunidade    prós/contras     botões      Comprar/Vender
                   + stop/alvo/tamanho    + opinião                        │
                                                                           ▼
                                                     Corretora SIMULADA (saldo, stop, alvo)
```

**Estratégia** (`bot/strategy.py`): segue a tendência e entra quando uma correção termina.
- Tendência: média de 50 períodos acima da de 200 (alta) ou abaixo (baixa)
- Correção terminou: o RSI tinha caído e voltou a subir (ou o espelho, na venda)
- Confirmações dão pontos na "força": MACD, ADX (força da tendência), gráfico de 4h…
- Stop = 1,5× ATR (a "oscilação normal"), alvo = 3× ATR → ganha 2 quando acerta, perde 1 quando erra.
  Precisa acertar **~34%** só para empatar.
- **Tamanho da posição** é calculado para que, se bater no stop, você perca só **1% do saldo**.

**IA** (`bot/ai_analyst.py`): o Claude recebe os números e escreve em português simples um
resumo, prós, contras e a opinião dele — que pode ser "aguardar". Sem chave da API, o bot
funciona do mesmo jeito, só sem a opinião da IA.

---

### Passo a passo

#### 1. Instalar
Precisa de Python 3.10+.
```bash
cd trading-bot
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

#### 2. Configurar
```bash
cp .env.example .env
```
Abra o `.env` e preencha:
- `TELEGRAM_BOT_TOKEN` – o token do seu bot (no Telegram, fale com **@BotFather** → `/mybots` → seu bot → *API Token*)
- `ANTHROPIC_API_KEY` – crie em https://console.anthropic.com → *API Keys* (é pago por uso; cada análise custa centavos)

#### 3. Descobrir seu chat id
```bash
python main.py
```
Mande `/start` pro bot no Telegram. Ele responde com seu **chat id**. Coloque em
`TELEGRAM_CHAT_ID` no `.env` e reinicie (Ctrl+C e `python main.py` de novo).
> Isso é segurança: só você consegue apertar os botões.

#### 4. Antes de tudo: veja como a estratégia foi no passado
```bash
python main.py --backtest     # testa nos últimos ~2 anos (demora 1-2 min por ativo)
python main.py --teste        # procura oportunidade agora e mostra no terminal
```

#### 5. Ligar
```bash
python main.py
```
O bot procura oportunidades a cada 15 min (só com o mercado aberto: domingo 21h até sexta 21h UTC).
Ele **precisa ficar ligado** para funcionar: deixe o computador ligado ou use um servidor
barato (VPS de ~US$5/mês, ex: Hetzner, DigitalOcean, Oracle Free Tier).

---

### Comandos no Telegram

| Comando | O que faz |
|---|---|
| `/scan` | Procura oportunidades agora |
| `/posicoes` | Posições abertas, lucro/prejuízo atual e botão **Fechar** |
| `/saldo` | Saldo, % de acerto, fator de lucro |
| `/historico` | Últimos 10 trades |
| `/pausar` / `/retomar` | Para/volta a mandar sinais |
| `/ajuda` | Lista de comandos |

### Configurações (`.env`)

| Variável | Padrão | O que é |
|---|---|---|
| `SYMBOLS` | `EURUSD,GBPUSD,USDJPY,XAUUSD` | Ativos (também: `AUDUSD`, `USDCAD`) |
| `MIN_SCORE` | `60` | Força mínima pra mandar sinal. Maior = menos sinais, mais seletivo |
| `RISK_PER_TRADE` | `0.01` | % do saldo arriscado por trade (0.01 = 1%). **Não passe de 2%** |
| `MAX_OPEN_POSITIONS` | `3` | Máximo de posições ao mesmo tempo |
| `SIGNAL_TTL_MIN` | `60` | Tempo que os botões valem |
| `PAPER_BALANCE` | `10000` | Saldo inicial da conta simulada (USD) |
| `AI_ENABLED` | `true` | Liga/desliga a opinião do Claude |

Proteções embutidas: não repete o mesmo sinal por 4h, não abre 2 posições no mesmo ativo,
cancela o sinal se o preço já andou demais quando você apertar, e se stop e alvo forem
tocados no mesmo candle conta como stop (pior caso).

---

### Glossário rápido

- **Pip** – a menor "casinha" de preço. EUR/USD: 0,0001. USD/JPY: 0,01. Ouro: 0,10.
- **Lote** – tamanho da operação. 1 lote de moeda = 100.000 unidades (no EUR/USD, 1 pip ≈ US$10). 0,01 lote = "micro lote" (1 pip ≈ US$0,10).
- **Stop (stop loss)** – preço onde você aceita que errou e sai com perda pequena.
- **Alvo (take profit)** – preço onde você embolsa o lucro.
- **Spread** – diferença entre preço de compra e venda; é o custo da corretora.
- **Alavancagem** – a corretora deixa você operar mais do que tem. Aumenta ganho **e perda**. É por isso que o tamanho da posição importa tanto.
- **ATR** – o quanto o preço costuma oscilar por hora. Usado para não colocar o stop perto demais.
- **RSI** – mede se o preço subiu/caiu "rápido demais" (0-100).

---

### Próximos passos (quando o simulado mostrar resultado)

1. **Conta demo numa corretora** com MetaTrader 5 e conectar via API (ex: MetaApi, que dá acesso
   ao MT5 por API na nuvem). O código já está separado: basta criar outra classe "broker" com os
   mesmos métodos do `PaperBroker` (`open`, `close`, `check_stops`).
2. **Calendário econômico**: pausar sinais perto de notícias fortes (juros do Fed, payroll, inflação).
3. **Ajustar a estratégia** com base no backtest e no histórico real dos seus trades simulados.

### Testes
```bash
pip install pytest
python -m pytest -q
```

---

# Parte 2: Código

## `requirements.txt`

````text
python-telegram-bot[job-queue]>=22.0,<23
anthropic>=2.0
yfinance>=0.2.40
pandas>=2.0
numpy>=1.26
python-dotenv>=1.0
````

## `.env.example`

````bash
# ---- Telegram ----
# Token do seu bot (o BotFather te dá isso)
TELEGRAM_BOT_TOKEN=
# Seu chat id (mande /start pro bot que ele te diz). Vários: 123,456
TELEGRAM_CHAT_ID=

# ---- IA (Claude) ----
# Chave da API: https://console.anthropic.com  → API Keys
ANTHROPIC_API_KEY=
AI_ENABLED=true
CLAUDE_MODEL=claude-opus-5-5

# ---- Estratégia ----
# Ativos: EURUSD, GBPUSD, AUDUSD, USDJPY, USDCAD, XAUUSD (ouro)
SYMBOLS=EURUSD,GBPUSD,USDJPY,XAUUSD
SCAN_INTERVAL_MIN=15
# Só manda sinal com força >= isso (0-100)
MIN_SCORE=60
# Não repete o mesmo sinal no mesmo ativo por X horas
COOLDOWN_HOURS=4
# Quanto tempo os botões ficam valendo
SIGNAL_TTL_MIN=60

# ---- Conta simulada / risco ----
PAPER_BALANCE=10000
# 0.01 = arrisca 1% do saldo por trade
RISK_PER_TRADE=0.01
MAX_OPEN_POSITIONS=3
DATA_DIR=data
````

## `.gitignore`

````text
.env
data/
__pycache__/
.pytest_cache/
*.pyc
.venv/
````

## `main.py`

````python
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
````

## `bot/__init__.py`

_(arquivo vazio: só precisa existir para o Python reconhecer a pasta `bot` como pacote)_

## `bot/config.py`

````python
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
````

## `bot/indicators.py`

````python
"""Indicadores técnicos básicos (EMA, RSI, ATR, MACD, ADX)."""
from __future__ import annotations

import numpy as np
import pandas as pd


def ema(series: pd.Series, n: int) -> pd.Series:
    return series.ewm(span=n, adjust=False).mean()


def rsi(close: pd.Series, n: int = 14) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    out = 100 - 100 / (1 + rs)
    return out.fillna(100.0)


def true_range(df: pd.DataFrame) -> pd.Series:
    prev_close = df["close"].shift()
    return pd.concat(
        [df["high"] - df["low"], (df["high"] - prev_close).abs(), (df["low"] - prev_close).abs()], axis=1
    ).max(axis=1)


def atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    return true_range(df).ewm(alpha=1 / n, adjust=False).mean()


def macd(close: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    line = ema(close, fast) - ema(close, slow)
    sig = ema(line, signal)
    return pd.DataFrame({"macd": line, "signal": sig, "hist": line - sig})


def adx(df: pd.DataFrame, n: int = 14) -> pd.Series:
    up = df["high"].diff()
    down = -df["low"].diff()
    plus_dm = np.where((up > down) & (up > 0), up, 0.0)
    minus_dm = np.where((down > up) & (down > 0), down, 0.0)
    atr_ = atr(df, n)
    plus_di = 100 * pd.Series(plus_dm, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / atr_
    minus_di = 100 * pd.Series(minus_dm, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / atr_
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di).replace(0, np.nan)
    return dx.ewm(alpha=1 / n, adjust=False).mean().fillna(0.0)
````

## `bot/market_data.py`

````python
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
````

## `bot/strategy.py`

````python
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
````

## `bot/ai_analyst.py`

````python
"""Segunda opinião da IA (Claude) sobre cada oportunidade.

A estratégia técnica encontra o sinal; o Claude lê os números e escreve, em
português simples, um resumo, prós, contras e uma opinião honesta (inclusive
"aguardar"). Se a IA estiver desligada ou falhar, o bot usa só os prós/contras
da estratégia — ele nunca para por causa disso.
"""
from __future__ import annotations

import json
import logging

import anthropic

from .config import Instrument, settings
from .strategy import Setup

log = logging.getLogger(__name__)

SYSTEM = """Você é um analista de trading que ajuda um iniciante brasileiro a avaliar
oportunidades em Forex e ouro. Escreva em português do Brasil, linguagem simples,
sem jargão sem explicação. Seja honesto e cético: o objetivo é proteger o dinheiro
dele, não empolgar. Se o sinal for fraco ou arriscado, diga "aguardar".
Nunca prometa lucro. Cada item de prós/contras deve ter no máximo 120 caracteres.
Dê de 2 a 4 prós e de 2 a 4 contras, baseados nos números fornecidos."""

SCHEMA = {
    "type": "object",
    "properties": {
        "resumo": {"type": "string", "description": "1-2 frases explicando o que está acontecendo no gráfico"},
        "pros": {"type": "array", "items": {"type": "string"}},
        "contras": {"type": "array", "items": {"type": "string"}},
        "opiniao": {"type": "string", "enum": ["comprar", "vender", "aguardar"]},
        "confianca": {"type": "string", "enum": ["baixa", "média", "alta"]},
        "justificativa": {"type": "string", "description": "1 frase explicando a opinião"},
    },
    "required": ["resumo", "pros", "contras", "opiniao", "confianca", "justificativa"],
    "additionalProperties": False,
}

_client: anthropic.AsyncAnthropic | None = None


def _get_client() -> anthropic.AsyncAnthropic:
    global _client
    if _client is None:
        _client = anthropic.AsyncAnthropic(timeout=90.0)
    return _client


async def review(setup: Setup, inst: Instrument) -> dict | None:
    """Pede a opinião do Claude. Devolve None se a IA estiver indisponível."""
    if not settings.ai_enabled:
        return None
    payload = {
        "ativo": f"{inst.name} ({inst.description})",
        "sinal_da_estrategia": "COMPRA" if setup.direction == "buy" else "VENDA",
        "forca_0_100": setup.score,
        "preco": setup.price,
        "stop": setup.stop,
        "alvo": setup.target,
        "risco_retorno": "1:2",
        "indicadores_1h": setup.indicators,
        "pros_da_estrategia": setup.pros,
        "contras_da_estrategia": setup.cons,
        "horario_utc": setup.created_at,
    }
    try:
        response = await _get_client().beta.messages.create(
            model=settings.claude_model,
            max_tokens=4000,
            system=SYSTEM,
            output_config={"effort": "medium", "format": {"type": "json_schema", "schema": SCHEMA}},
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            messages=[{
                "role": "user",
                "content": "Avalie esta oportunidade de trade:\n" + json.dumps(payload, ensure_ascii=False, indent=2),
            }],
        )
    except anthropic.APIConnectionError as e:
        log.warning("IA indisponível (conexão): %s", e)
        return None
    except anthropic.APIStatusError as e:
        log.warning("IA indisponível (HTTP %s): %s", e.status_code, e.message)
        return None
    except anthropic.AnthropicError as e:  # ex: nenhuma credencial configurada
        log.warning("IA indisponível: %s", e)
        return None

    if response.stop_reason in ("refusal", "max_tokens"):
        log.warning("IA não respondeu por completo (stop_reason=%s)", response.stop_reason)
        return None
    text = next((b.text for b in response.content if b.type == "text"), None)
    if not text:
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        log.warning("Resposta da IA não é JSON válido")
        return None
````

## `bot/broker.py`

````python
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
````

## `bot/messages.py`

````python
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
````

## `bot/telegram_bot.py`

````python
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
````

## `bot/backtest.py`

````python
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
````

## `tests/conftest.py`

````python
import os
import sys
import tempfile
from pathlib import Path

os.environ["TELEGRAM_CHAT_ID"] = "111"
os.environ["DATA_DIR"] = tempfile.mkdtemp()
os.environ["AI_ENABLED"] = "false"
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
````

## `tests/test_bot.py`

````python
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
````
