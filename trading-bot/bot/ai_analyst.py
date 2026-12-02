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
