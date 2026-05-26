from datetime import datetime, timezone, timedelta
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from pgvector.sqlalchemy import Vector
from app.models import CacheEntry
from app.config import settings
from app.services.embedding import embed, normalize_messages, messages_hash


async def cache_lookup(
    db: AsyncSession,
    messages: list[dict[str, Any]],
    model: str,
) -> dict | None:
    if not settings.cache_enabled:
        return None

    msg_hash = messages_hash(messages)

    # Exact match first (fast path)
    exact = await db.execute(
        select(CacheEntry).where(
            CacheEntry.messages_hash == msg_hash,
            CacheEntry.expires_at > datetime.now(timezone.utc),
        )
    )
    entry = exact.scalar_one_or_none()
    if entry:
        await db.execute(
            update(CacheEntry)
            .where(CacheEntry.id == entry.id)
            .values(hit_count=CacheEntry.hit_count + 1)
        )
        await db.commit()
        return entry.response_body

    # Semantic similarity search
    try:
        query_embedding = embed(normalize_messages(messages))
    except Exception:
        return None  # embedding unavailable, skip semantic cache

    result = await db.execute(
        select(CacheEntry)
        .where(CacheEntry.expires_at > datetime.now(timezone.utc))
        .order_by(CacheEntry.messages_embedding.cosine_distance(query_embedding))
        .limit(1)
    )
    entry = result.scalar_one_or_none()

    if entry and entry.messages_embedding is not None:
        distance = _cosine_distance(query_embedding, entry.messages_embedding)
        similarity = 1.0 - distance
        if similarity >= settings.cache_similarity_threshold:
            await db.execute(
                update(CacheEntry)
                .where(CacheEntry.id == entry.id)
                .values(hit_count=CacheEntry.hit_count + 1)
            )
            await db.commit()
            return entry.response_body

    return None


async def cache_store(
    db: AsyncSession,
    messages: list[dict[str, Any]],
    model: str,
    request_body: dict,
    response_body: dict,
) -> None:
    if not settings.cache_enabled:
        return

    msg_hash = messages_hash(messages)
    expires_at = datetime.now(timezone.utc) + timedelta(hours=settings.cache_ttl_hours)

    try:
        embedding = embed(normalize_messages(messages))
    except Exception:
        embedding = None

    entry = CacheEntry(
        messages_hash=msg_hash,
        messages_embedding=embedding,
        model=model,
        request_body=request_body,
        response_body=response_body,
        expires_at=expires_at,
    )
    db.add(entry)
    try:
        await db.commit()
    except Exception:
        await db.rollback()  # duplicate key on race condition, safe to ignore


def _cosine_distance(a: list[float], b: list[float]) -> float:
    import math
    dot = sum(x * y for x, y in zip(a, b))
    mag_a = math.sqrt(sum(x ** 2 for x in a))
    mag_b = math.sqrt(sum(x ** 2 for x in b))
    if mag_a == 0 or mag_b == 0:
        return 1.0
    return 1.0 - dot / (mag_a * mag_b)
