"""Minimal client for any OpenAI-compatible /chat/completions endpoint."""

import asyncio
import logging

import httpx

from app.core.config import settings

log = logging.getLogger("llm")

# Reasoning models can take a while before answering
TIMEOUT = httpx.Timeout(90.0, connect=10.0)
RETRYABLE = {429, 500, 502, 503, 504}
RETRIES = 3


class LLMError(RuntimeError):
    """The provider failed or returned something unexpected."""


def models_to_try() -> list[str]:
    """Main model first, then the fallback if one is configured."""
    models = [settings.llm_model]
    fallback = settings.llm_fallback_model
    if fallback and fallback != settings.llm_model:
        models.append(fallback)
    return models


async def _post(client: httpx.AsyncClient, model: str, messages: list[dict], tools: list[dict]):
    return await client.post(
        f"{settings.llm_base_url.rstrip('/')}/chat/completions",
        headers={"Authorization": f"Bearer {settings.llm_api_key}"},
        json={
            "model": model,
            "messages": messages,
            "tools": tools,
            "tool_choice": "auto",
            "temperature": 0.2,
        },
    )


async def chat(messages: list[dict], tools: list[dict]) -> dict:
    """One completion with tools, retrying overloads with backoff and an optional fallback model."""
    last_status: int | None = None

    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        for model in models_to_try():
            for attempt in range(RETRIES):
                try:
                    res = await _post(client, model, messages, tools)
                except httpx.TimeoutException as e:
                    log.warning("LLM %s timed out: %r", model, e)
                    raise LLMError("The LLM provider took too long to answer") from e
                except httpx.HTTPError as e:
                    log.warning("LLM %s request failed: %r", model, e)
                    raise LLMError("Could not reach the LLM provider") from e

                if res.status_code == 200:
                    try:
                        return res.json()["choices"][0]["message"]
                    except (KeyError, IndexError, ValueError) as e:
                        raise LLMError("Unexpected response from the LLM provider") from e

                last_status = res.status_code
                log.warning("LLM %s returned %s: %s", model, res.status_code, res.text[:500])
                if res.status_code not in RETRYABLE:
                    raise LLMError(f"LLM provider returned {res.status_code}")
                await asyncio.sleep(2**attempt)  # 1 s, 2 s, 4 s

    if last_status == 429:
        raise LLMError("The AI quota is exhausted for now. Try again in a minute.")
    raise LLMError("The AI model is overloaded right now. Try again in a minute.")
