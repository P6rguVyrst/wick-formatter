"""Minimal Ollama / OpenAI-compatible endpoint client."""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

import httpx


@dataclass
class OllamaConfig:
    endpoint: str = "http://localhost:11434/v1"
    model: str = "llama3.1:8b-instruct-q4_K_M"
    api_key_env: str | None = None
    timeout_seconds: float = 300.0


def _auth_header(cfg: OllamaConfig) -> dict[str, str]:
    if not cfg.api_key_env:
        return {}
    token = os.environ.get(cfg.api_key_env)
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


def complete(cfg: OllamaConfig, prompt: str) -> str:
    """Send a single prompt to the endpoint and return the text reply.

    Uses the OpenAI-compatible /chat/completions surface.
    """
    url = cfg.endpoint.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": cfg.model,
        "messages": [
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
    }
    with httpx.Client(timeout=cfg.timeout_seconds) as client:
        response = client.post(
            url, json=payload, headers=_auth_header(cfg)
        )
        response.raise_for_status()
        data = response.json()
    return data["choices"][0]["message"]["content"]
