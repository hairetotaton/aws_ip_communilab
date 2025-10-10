#!/usr/bin/env python3
"""Shared embedding client utilities."""
from __future__ import annotations

import os
import sys
from typing import List

import requests

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://54.80.195.41:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "bge-m3")


class OllamaEmbeddings:
    """Minimal client for the Ollama embedding endpoint."""

    def __init__(self, model: str = OLLAMA_MODEL, host: str = OLLAMA_HOST) -> None:
        self.model = model
        self.url = f"{host}/api/embeddings"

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
