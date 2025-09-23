#!/usr/bin/env python3
"""Query the pre-computed FAISS index for interpreter similarity."""

from __future__ import annotations

import json
import os
import sys
from typing import Dict, Iterable, List, Set

import faiss
import numpy as np
import pickle

from embedding_client import OllamaEmbeddings

DEFAULT_INDEX_DIR = os.path.join(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')), 'faiss_ollama_index')
INDEX_DIR = os.getenv('FAISS_INDEX_DIR', DEFAULT_INDEX_DIR)
FAISS_INDEX_PATH = os.path.join(INDEX_DIR, 'index.faiss')
FAISS_PKL_PATH = os.path.join(INDEX_DIR, 'index.pkl')

_EMBEDDING_CLIENT = OllamaEmbeddings()
_FAISS_INDEX: faiss.Index | None = None
_DOCSTORE = None
_INDEX_TO_DOC_ID: Dict[int, str] | None = None
_FAISS_ID_TO_TALENT: Dict[int, str] | None = None


def _load_vector_store() -> None:
    global _FAISS_INDEX, _DOCSTORE, _INDEX_TO_DOC_ID, _FAISS_ID_TO_TALENT
    if _FAISS_INDEX is not None:
        return

    if not os.path.exists(FAISS_INDEX_PATH) or not os.path.exists(FAISS_PKL_PATH):
        raise FileNotFoundError("FAISS index files not found")

    _FAISS_INDEX = faiss.read_index(FAISS_INDEX_PATH)
    with open(FAISS_PKL_PATH, 'rb') as handle:
        docstore, index_to_docstore_id = pickle.load(handle)

    _DOCSTORE = docstore
    _INDEX_TO_DOC_ID = index_to_docstore_id

    id_to_talent: Dict[int, str] = {}
    for index_id, doc_key in index_to_docstore_id.items():
        document = docstore._dict.get(doc_key)
        if not document:
            continue
        talent_id = document.metadata.get('talent_id')
        if not talent_id:
            continue
        id_to_talent[int(index_id)] = talent_id

    _FAISS_ID_TO_TALENT = id_to_talent


def _embed_query(text: str) -> np.ndarray | None:
    if not text.strip():
        return None
    vector = _EMBEDDING_CLIENT.embed(text)
    if not vector:
        return None
    try:
        array = np.array(vector, dtype='float32').reshape(1, -1)
    except ValueError:
        return None
    return array


def _compute_scores(
    query_vector: np.ndarray,
    allowed_talent_ids: Set[str],
    top_k: int
) -> Dict[str, float]:
    if _FAISS_INDEX is None or _INDEX_TO_DOC_ID is None or _FAISS_ID_TO_TALENT is None:
        return {}

    search_limit = min(max(top_k * 20, 200), _FAISS_INDEX.ntotal)
    distances, indices = _FAISS_INDEX.search(query_vector, search_limit)

    scores: Dict[str, float] = {}
    for index_id, distance in zip(indices[0], distances[0]):
        if index_id == -1:
            continue
        talent_id = _FAISS_ID_TO_TALENT.get(int(index_id))
        if not talent_id:
            continue
        if allowed_talent_ids and talent_id not in allowed_talent_ids:
            continue
        similarity = 1.0 / (1.0 + float(distance) ** 0.5)
        previous = scores.get(talent_id)
        if previous is None or similarity > previous:
            scores[talent_id] = similarity
        if allowed_talent_ids and len(scores) >= len(allowed_talent_ids):
            # Because every allowed talent has been assigned a score.
            break
    if scores:
        max_score = max(scores.values())
        if max_score > 0:
            for talent_id in list(scores.keys()):
                scores[talent_id] = scores[talent_id] / max_score
    return scores


def rank_talent_ids(query_text: str, candidate_ids: Iterable[str], top_k: int = 20) -> List[Dict[str, float]]:
    _load_vector_store()
    query_vector = _embed_query(query_text)
    if query_vector is None:
        return []

    allowed_set = {candidate for candidate in candidate_ids if candidate}
    scores = _compute_scores(query_vector, allowed_set, top_k)
    if not scores and allowed_set:
        # Fall back to unrestricted search to at least provide some ranking.
        scores = _compute_scores(query_vector, set(), top_k)

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [
        {"talentId": talent_id, "score": float(score)}
        for talent_id, score in ranked[:top_k]
    ]


def main() -> None:
    raw_input = sys.stdin.read()
    try:
        payload = json.loads(raw_input or '{}')
    except json.JSONDecodeError:
        print(json.dumps({"error": "Invalid JSON"}))
        return

    query_text = payload.get('query') or ''
    candidate_ids = payload.get('candidate_ids') or []
    top_k = payload.get('top_k') or 20
    try:
        top_k = int(top_k)
    except (TypeError, ValueError):
        top_k = 20

    try:
        results = rank_talent_ids(query_text, candidate_ids, top_k=top_k)
    except FileNotFoundError:
        print(json.dumps({"results": []}))
        return

    output = {"results": results}
    print(json.dumps(output))


if __name__ == '__main__':
    main()
