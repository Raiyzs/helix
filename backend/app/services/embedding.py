import hashlib
import json
from typing import Any

_model = None


def _get_model():
    global _model
    if _model is None:
        from fastembed import TextEmbedding
        _model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
    return _model


def embed(text: str) -> list[float]:
    model = _get_model()
    embeddings = list(model.embed([text]))
    return embeddings[0].tolist()


def normalize_messages(messages: list[dict[str, Any]]) -> str:
    """Stable string representation for hashing and embedding."""
    normalized = [
        {"role": m.get("role", ""), "content": str(m.get("content", ""))}
        for m in messages
    ]
    return json.dumps(normalized, sort_keys=True, ensure_ascii=False)


def messages_hash(messages: list[dict[str, Any]]) -> str:
    return hashlib.sha256(normalize_messages(messages).encode()).hexdigest()
