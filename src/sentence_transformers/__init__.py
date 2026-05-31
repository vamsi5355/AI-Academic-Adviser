from __future__ import annotations

import hashlib
import math
import re
from collections.abc import Iterable
from typing import Sequence

import numpy as np

_TOKEN_RE = re.compile(r"[a-z0-9]+")
_DIMENSIONS = 384
_SYNONYM_GROUPS = {
    "interest": {"interest", "interested", "interesting", "enjoy", "enjoys", "enjoyed", "like", "likes", "liked", "fascinated"},
    "subject": {"subject", "subjects", "topic", "topics", "field", "fields", "major", "discipline"},
    "schedule": {"schedule", "scheduling", "time", "times", "class", "classes", "lecture", "lectures", "am", "pm"},
    "science": {"science", "scientific", "physics", "chemistry", "biology", "math", "mathematics", "statistics", "computer", "computing", "informatics"},
    "quantum": {"quantum", "quanta"},
    "dislike": {"dislike", "dislikes", "hate", "hates", "avoid", "avoids", "unlike"},
}


class SentenceTransformer:
    def __init__(self, model_name: str) -> None:
        self.model_name = model_name

    def encode(
        self,
        texts: str | Sequence[str],
        normalize_embeddings: bool = False,
        show_progress_bar: bool = False,
        **_: object,
    ) -> np.ndarray:
        if isinstance(texts, str):
            batch = [texts]
        else:
            batch = list(texts)

        vectors = np.vstack([self._encode_text(text) for text in batch])
        if normalize_embeddings:
            norms = np.linalg.norm(vectors, axis=1, keepdims=True)
            norms[norms == 0] = 1.0
            vectors = vectors / norms
        return vectors

    def _encode_text(self, text: str) -> np.ndarray:
        vector = np.zeros(_DIMENSIONS, dtype=np.float32)
        tokens = _TOKEN_RE.findall(text.lower())
        expanded_tokens = self._expand_tokens(tokens)
        if not expanded_tokens:
            return vector

        for token in expanded_tokens:
            index = self._stable_hash(token) % _DIMENSIONS
            vector[index] += 1.0

        for first, second in zip(expanded_tokens, expanded_tokens[1:]):
            pair_index = self._stable_hash(f"{first}::{second}") % _DIMENSIONS
            vector[pair_index] += 0.5

        return vector

    def _expand_tokens(self, tokens: Iterable[str]) -> list[str]:
        expanded: list[str] = []
        for token in tokens:
            expanded.append(token)
            for canonical, synonyms in _SYNONYM_GROUPS.items():
                if token in synonyms:
                    expanded.append(canonical)
                    break
        return expanded

    @staticmethod
    def _stable_hash(value: str) -> int:
        digest = hashlib.sha256(value.encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big", signed=False)
