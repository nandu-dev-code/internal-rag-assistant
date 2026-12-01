import json
import math
import logging
from typing import List, Optional, Tuple
import httpx
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.entities import DocumentChunk, DocumentVersion, Document

logger = logging.getLogger(__name__)

DEPRECATED_EMBEDDING_MODELS = {
    "text-embedding-004",
    "embedding-001",
    "gemini-embedding-2-preview",
}


def normalize_gemini_embedding_model(model_name: str) -> str:
    cleaned = (model_name or "").strip()
    if not cleaned or cleaned in DEPRECATED_EMBEDDING_MODELS:
        return "gemini-embedding-001"
    return cleaned


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    norm_a = math.sqrt(sum(x * x for x in a))
    norm_b = math.sqrt(sum(y * y for y in b))
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def embed_texts(texts: List[str]) -> Optional[List[List[float]]]:
    """Generate embeddings using the configured live AI provider, or None if mock/unavailable."""
    if not texts:
        return []

    provider = (settings.AI_PROVIDER or "mock").lower()
    if provider == "gemini" and settings.GEMINI_API_KEY:
        try:
            from google import genai

            client = genai.Client(
                api_key=settings.GEMINI_API_KEY,
                http_options={
                    "timeout": settings.AI_TIMEOUT_SECONDS * 1000,
                    "retry_options": {"attempts": 1},
                },
            )
            model = normalize_gemini_embedding_model(settings.GEMINI_EMBEDDING_MODEL)
            vectors: List[List[float]] = []
            batch_size = 50
            for idx in range(0, len(texts), batch_size):
                batch = texts[idx : idx + batch_size]
                resp = client.models.embed_content(model=model, contents=batch)
                for emb in resp.embeddings:
                    vectors.append(list(emb.values))
            return vectors
        except Exception as exc:
            logger.warning("Gemini embedding call failed, falling back to keyword retrieval: %s", exc)
            return None

    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            base_url = settings.OPENAI_BASE_URL.rstrip("/")
            resp = httpx.post(
                f"{base_url}/embeddings",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={"model": settings.OPENAI_EMBEDDING_MODEL, "input": texts},
                timeout=settings.AI_TIMEOUT_SECONDS,
            )
            resp.raise_for_status()
            data = resp.json().get("data", [])
            data.sort(key=lambda item: item.get("index", 0))
            return [item["embedding"] for item in data]
        except Exception as exc:
            logger.warning("OpenAI embedding call failed, falling back to keyword retrieval: %s", exc)
            return None

    return None


def ensure_chunk_embeddings(
    authorized_rows: List[Tuple[DocumentChunk, DocumentVersion, Document]],
    db: Session,
) -> None:
    """Lazily compute and persist embeddings for authorized chunks missing embedding_json."""
    if (settings.AI_PROVIDER or "mock").lower() == "mock":
        return

    missing = [
        (chunk, doc)
        for chunk, _version, doc in authorized_rows
        if not chunk.embedding_json
    ]
    if not missing:
        return

    batch_size = 25
    for idx in range(0, len(missing), batch_size):
        batch_items = missing[idx : idx + batch_size]
        texts = [
            f"{doc.title} | {chunk.section_title or 'General'}\n{chunk.content}"
            for chunk, doc in batch_items
        ]
        vectors = embed_texts(texts)
        if not vectors or len(vectors) != len(batch_items):
            break
        for (chunk, _doc), vec in zip(batch_items, vectors):
            chunk.embedding_json = json.dumps(vec)
        db.commit()
