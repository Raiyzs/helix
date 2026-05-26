from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, Integer

from app.database import get_db
from app.models import RequestLog, Project, User, CacheEntry
from app.routers.auth import current_user

router = APIRouter(prefix="/metrics", tags=["metrics"])


@router.get("/overview")
async def overview(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    days: int = Query(default=30, le=90),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    project_ids = (await db.execute(
        select(Project.id).where(Project.owner_id == user.id)
    )).scalars().all()

    if not project_ids:
        return {"total_requests": 0, "total_cost_usd": 0, "cache_hit_rate": 0, "avg_latency_ms": 0}

    base = and_(RequestLog.project_id.in_(project_ids), RequestLog.created_at >= since)

    totals = (await db.execute(
        select(
            func.count(RequestLog.id).label("total"),
            func.coalesce(func.sum(RequestLog.cost_usd), 0).label("cost"),
            func.coalesce(func.avg(RequestLog.latency_ms), 0).label("avg_lat"),
            func.coalesce(func.sum(func.cast(RequestLog.cache_hit, Integer)), 0).label("cache_hits"),
        ).where(base)
    )).one()

    cache_hit_rate = (totals.cache_hits / totals.total * 100) if totals.total else 0

    return {
        "total_requests": totals.total,
        "total_cost_usd": round(float(totals.cost), 6),
        "cache_hit_rate": round(cache_hit_rate, 2),
        "avg_latency_ms": round(float(totals.avg_lat), 1),
    }


@router.get("/timeseries")
async def timeseries(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    days: int = Query(default=7, le=30),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    project_ids = (await db.execute(
        select(Project.id).where(Project.owner_id == user.id)
    )).scalars().all()

    if not project_ids:
        return []

    rows = (await db.execute(
        select(
            func.date_trunc("day", RequestLog.created_at).label("day"),
            func.count(RequestLog.id).label("requests"),
            func.coalesce(func.sum(RequestLog.cost_usd), 0).label("cost"),
        )
        .where(
            RequestLog.project_id.in_(project_ids),
            RequestLog.created_at >= since,
        )
        .group_by("day")
        .order_by("day")
    )).all()

    return [{"date": r.day.date().isoformat(), "requests": r.requests, "cost_usd": round(float(r.cost), 6)} for r in rows]


@router.get("/models")
async def model_breakdown(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    days: int = Query(default=30, le=90),
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    project_ids = (await db.execute(
        select(Project.id).where(Project.owner_id == user.id)
    )).scalars().all()

    if not project_ids:
        return []

    rows = (await db.execute(
        select(
            RequestLog.model_used,
            func.count(RequestLog.id).label("requests"),
            func.coalesce(func.sum(RequestLog.cost_usd), 0).label("cost"),
            func.coalesce(func.avg(RequestLog.latency_ms), 0).label("avg_lat"),
        )
        .where(RequestLog.project_id.in_(project_ids), RequestLog.created_at >= since)
        .group_by(RequestLog.model_used)
        .order_by(func.sum(RequestLog.cost_usd).desc())
        .limit(20)
    )).all()

    return [{"model": r.model_used, "requests": r.requests,
             "cost_usd": round(float(r.cost), 6), "avg_latency_ms": round(float(r.avg_lat), 1)}
            for r in rows]


@router.get("/requests")
async def request_log(
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
    limit: int = Query(default=50, le=200),
    offset: int = 0,
):
    project_ids = (await db.execute(
        select(Project.id).where(Project.owner_id == user.id)
    )).scalars().all()

    rows = (await db.execute(
        select(RequestLog)
        .where(RequestLog.project_id.in_(project_ids))
        .order_by(RequestLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )).scalars().all()

    return [
        {
            "id": str(r.id),
            "model_requested": r.model_requested,
            "model_used": r.model_used,
            "prompt_tokens": r.prompt_tokens,
            "completion_tokens": r.completion_tokens,
            "cost_usd": round(r.cost_usd or 0, 6),
            "latency_ms": r.latency_ms,
            "cache_hit": r.cache_hit,
            "status": r.status,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


@router.get("/cache")
async def cache_stats(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    total_entries = (await db.execute(func.count(CacheEntry.id))).scalar() or 0
    total_hits = (await db.execute(func.coalesce(func.sum(CacheEntry.hit_count), 0))).scalar() or 0
    return {"total_entries": total_entries, "total_hits": total_hits}
