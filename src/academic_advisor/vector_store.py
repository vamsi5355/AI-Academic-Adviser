from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import chromadb
from sentence_transformers import SentenceTransformer

from academic_advisor.config import get_settings


class EmbeddingService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self._model: SentenceTransformer | None = None

    @property
    def model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(self.settings.embedding_model_name)
        return self._model

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        embeddings = self.model.encode(texts, normalize_embeddings=True)
        return [embedding.tolist() for embedding in embeddings]

    def embed_query(self, text: str) -> list[float]:
        return self.embed_texts([text])[0]


class VectorStoreManager:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.embedding_service = get_embedding_service()
        self.client = chromadb.PersistentClient(path=str(self.settings.chroma_db_path))
        self.collection = self.client.get_or_create_collection(
            name="advisor_memory",
            metadata={"hnsw:space": "cosine"},
        )

    def count(self) -> int:
        return self.collection.count()

    def upsert_memory(self, memory_id: str, text: str, metadata: dict[str, Any]) -> None:
        self.collection.upsert(
            ids=[memory_id],
            documents=[text],
            embeddings=self.embedding_service.embed_texts([text]),
            metadatas=[metadata],
        )

    def query(self, user_id: str, query_text: str, top_k: int = 3) -> list[dict[str, Any]]:
        if self.collection.count() == 0:
            return []

        result = self.collection.query(
            query_embeddings=[self.embedding_service.embed_query(query_text)],
            n_results=top_k,
            where={"user_id": user_id},
            include=["documents", "metadatas", "distances"],
        )

        documents = result.get("documents", [[]])[0]
        metadatas = result.get("metadatas", [[]])[0]
        distances = result.get("distances", [[]])[0]

        retrieved: list[dict[str, Any]] = []
        for document, metadata, distance in zip(documents, metadatas, distances, strict=False):
            score = max(0.0, 1.0 - float(distance))
            retrieved.append({"content": document, "metadata": metadata or {}, "score": round(score, 4)})
        return retrieved


@lru_cache(maxsize=1)
def get_embedding_service() -> EmbeddingService:
    return EmbeddingService()


@lru_cache(maxsize=1)
def get_vector_store_manager() -> VectorStoreManager:
    return VectorStoreManager()
