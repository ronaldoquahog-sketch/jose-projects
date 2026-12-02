# 🤖 Bot de Trading no Telegram (Forex + Ouro) com IA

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

## ⚠️ Leia antes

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

## Como funciona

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

## Passo a passo

### 1. Instalar
Precisa de Python 3.10+.
```bash
cd trading-bot
python -m venv .venv
source .venv/bin/activate        # no Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configurar
```bash
cp .env.example .env
```
Abra o `.env` e preencha:
- `TELEGRAM_BOT_TOKEN` – o token do seu bot (no Telegram, fale com **@BotFather** → `/mybots` → seu bot → *API Token*)
- `ANTHROPIC_API_KEY` – crie em https://console.anthropic.com → *API Keys* (é pago por uso; cada análise custa centavos)

### 3. Descobrir seu chat id
```bash
python main.py
```
Mande `/start` pro bot no Telegram. Ele responde com seu **chat id**. Coloque em
`TELEGRAM_CHAT_ID` no `.env` e reinicie (Ctrl+C e `python main.py` de novo).
> Isso é segurança: só você consegue apertar os botões.

### 4. Antes de tudo: veja como a estratégia foi no passado
```bash
python main.py --backtest     # testa nos últimos ~2 anos (demora 1-2 min por ativo)
python main.py --teste        # procura oportunidade agora e mostra no terminal
```

### 5. Ligar
```bash
python main.py
```
O bot procura oportunidades a cada 15 min (só com o mercado aberto: domingo 21h até sexta 21h UTC).
Ele **precisa ficar ligado** para funcionar: deixe o computador ligado ou use um servidor
barato (VPS de ~US$5/mês, ex: Hetzner, DigitalOcean, Oracle Free Tier).

---

## Comandos no Telegram

| Comando | O que faz |
|---|---|
| `/scan` | Procura oportunidades agora |
| `/posicoes` | Posições abertas, lucro/prejuízo atual e botão **Fechar** |
| `/saldo` | Saldo, % de acerto, fator de lucro |
| `/historico` | Últimos 10 trades |
| `/pausar` / `/retomar` | Para/volta a mandar sinais |
| `/ajuda` | Lista de comandos |

## Configurações (`.env`)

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

## Glossário rápido

- **Pip** – a menor "casinha" de preço. EUR/USD: 0,0001. USD/JPY: 0,01. Ouro: 0,10.
- **Lote** – tamanho da operação. 1 lote de moeda = 100.000 unidades (no EUR/USD, 1 pip ≈ US$10). 0,01 lote = "micro lote" (1 pip ≈ US$0,10).
- **Stop (stop loss)** – preço onde você aceita que errou e sai com perda pequena.
- **Alvo (take profit)** – preço onde você embolsa o lucro.
- **Spread** – diferença entre preço de compra e venda; é o custo da corretora.
- **Alavancagem** – a corretora deixa você operar mais do que tem. Aumenta ganho **e perda**. É por isso que o tamanho da posição importa tanto.
- **ATR** – o quanto o preço costuma oscilar por hora. Usado para não colocar o stop perto demais.
- **RSI** – mede se o preço subiu/caiu "rápido demais" (0-100).

---

## Próximos passos (quando o simulado mostrar resultado)

1. **Conta demo numa corretora** com MetaTrader 5 e conectar via API (ex: MetaApi, que dá acesso
   ao MT5 por API na nuvem). O código já está separado: basta criar outra classe "broker" com os
   mesmos métodos do `PaperBroker` (`open`, `close`, `check_stops`).
2. **Calendário econômico**: pausar sinais perto de notícias fortes (juros do Fed, payroll, inflação).
3. **Ajustar a estratégia** com base no backtest e no histórico real dos seus trades simulados.

## Testes
```bash
pip install pytest
python -m pytest -q
```
