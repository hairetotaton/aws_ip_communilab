#!/usr/bin/env python3
"""Shared embedding client utilities."""
from __future__ import annotations

import os
import sys
from typing import List

import requests

EMBEDDING_HOST = os.getenv("EMBEDDING_HOST")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "bge-m3")

if not EMBEDDING_HOST:
    raise RuntimeError(
        "EMBEDDING_HOST environment variable must be set. "
        "Update your deployment configuration (e.g., .env) with EMBEDDING_HOST=http(s)://<host>."
    )


class OllamaEmbeddings:
    """Minimal client for the Ollama embedding endpoint."""

    def __init__(self, model: str = OLLAMA_MODEL, host: str = EMBEDDING_HOST) -> None:
        self.model = model
        normalized_host = host.rstrip("/")
        self.url = f"{normalized_host}/api/embeddings"

    def embed(self, text: str) -> List[float]:
        payload = {"model": self.model, "prompt": text}
        try:
            response = requests.post(self.url, json=payload, timeout=30)
            response.raise_for_status()
            vector = response.json().get("embedding", [])
            return [float(x) for x in vector]
        except requests.RequestException as error:  # noqa: BLE001
            print(f"[Embedding Warning] {error}", file=sys.stderr)
            return []
