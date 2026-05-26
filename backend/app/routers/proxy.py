"""
OpenAI-compatible proxy — the core of Helix.
Handles /v1/chat/completions, /v1/completions, /v1/models.
"""
import time
import asyncio
from datetime import datetime, timezone
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models import ApiKey, RequestLog, Provider
from app.config import settings
from app.crypto import hash_key
from app.cost_table import calculate_cost
from app.services import cache as cache_svc
from app.services import router as router_svc
from app.services import ratelimit
from app.services.anthropic_compat import openai_to_anthropic, anthropic_to_openai

router = APIRouter()


async def _resolve_api_key(request: Request, db: AsyncSession) -> ApiKey:
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token")
    raw_key = auth.removeprefix("Bearer ").strip()
    key_hash = hash_key(raw_key)

    result = await db.execute(
        select(ApiKey).where(
            ApiKey.key_hash == key_hash,
            ApiKey.is_active == True,
        )
    )
    api_key = result.scalar_one_or_none()
    if not api_key:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return api_key


@router.get("/v1/models")
async def list_models(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    api_key = await _resolve_api_key(request, db)
    providers = (await db.execute(select(Provider).where(Provider.is_active == True))).scalars().all()
    models = []
    seen = set()
    for p in providers:
        for m in (p.models or []):
            if m not in seen:
                seen.add(m)
                models.append({"id": m, "object": "model", "owned_by": p.provider_type})
    return {"object": "list", "data": models}


@router.post("/v1/chat/completions")
async def chat_completions(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    api_key = await _resolve_api_key(request, db)
    body: dict[str, Any] = await request.json()
    model = body.get("model", "gpt-4o-mini")
    messages = body.get("messages", [])
    stream = bool(body.get("stream", False))
    max_tokens = body.get("max_tokens")

    # --- Rate limiting ---
    allowed, retry_after = await ratelimit.check_rate_limit(str(api_key.id), api_key.rate_limit_rpm)
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail="Rate limit exceeded",
            headers={"Retry-After": str(retry_after)},
        )

    # --- Semantic cache (skip for streaming) ---
    if not stream and messages:
        cached = await cache_svc.cache_lookup(db, messages, model)
        if cached:
            await _log_request(db, api_key, model, model, 0, 0, 0.0, 0, cache_hit=True)
            return cached

    # --- Resolve provider ---
    route = await router_svc.resolve_provider(db, str(api_key.project_id), model, max_tokens)
    if not route:
        raise HTTPException(status_code=502, detail=f"No provider configured for model '{model}'")
    provider, effective_model = route

    # --- Build upstream request ---
    body["model"] = effective_model
    is_anthropic = provider.provider_type == "anthropic"
    if is_anthropic:
        upstream_body = openai_to_anthropic(body)
        upstream_url = f"{provider.base_url.rstrip('/')}/messages"
    else:
        upstream_body = body
        upstream_url = f"{provider.base_url.rstrip('/')}/chat/completions"

    headers = router_svc.build_provider_headers(provider)
    start_ms = time.monotonic()

    async def _do_request() -> httpx.Response:
        async with httpx.AsyncClient(timeout=settings.default_timeout_seconds) as client:
            return await client.post(upstream_url, json=upstream_body, headers=headers)

    # --- With retry + fallback ---
    upstream_resp = None
    used_provider = provider
    for attempt in range(settings.max_retries + 1):
        try:
            upstream_resp = await _do_request()
            if upstream_resp.status_code < 500:
                break
        except (httpx.TimeoutException, httpx.ConnectError):
            pass

        # Try fallback provider
        fallback = await router_svc.get_fallback_provider(
            db, str(api_key.project_id), model, str(provider.id)
        )
        if not fallback:
            break
        used_provider, effective_model = fallback
        body["model"] = effective_model
        is_anthropic = used_provider.provider_type == "anthropic"
        if is_anthropic:
            upstream_body = openai_to_anthropic(body)
            upstream_url = f"{used_provider.base_url.rstrip('/')}/messages"
        else:
            upstream_body = body
            upstream_url = f"{used_provider.base_url.rstrip('/')}/chat/completions"
        headers = router_svc.build_provider_headers(used_provider)

    if upstream_resp is None or upstream_resp.status_code >= 500:
        await _log_request(db, api_key, model, effective_model, 0, 0, 0.0,
                           int((time.monotonic() - start_ms) * 1000), status="error",
                           error=f"Provider error: {upstream_resp.status_code if upstream_resp else 'timeout'}")
        raise HTTPException(status_code=502, detail="Upstream provider error")

    latency_ms = int((time.monotonic() - start_ms) * 1000)

    if upstream_resp.status_code != 200:
        error_body = upstream_resp.text
        await _log_request(db, api_key, model, effective_model, 0, 0, 0.0, latency_ms,
                           status="error", error=error_body[:500])
        return Response(
            content=error_body,
            status_code=upstream_resp.status_code,
            media_type="application/json",
        )

    # --- Streaming passthrough ---
    if stream:
        async def _stream_gen():
            async with httpx.AsyncClient(timeout=settings.default_timeout_seconds) as client:
                async with client.stream("POST", upstream_url, json=upstream_body, headers=headers) as resp:
                    async for chunk in resp.aiter_bytes():
                        yield chunk
        return StreamingResponse(_stream_gen(), media_type="text/event-stream")

    # --- Parse response ---
    response_json = upstream_resp.json()
    if is_anthropic:
        response_json = anthropic_to_openai(response_json, effective_model)

    usage = response_json.get("usage", {})
    prompt_tokens = usage.get("prompt_tokens", 0)
    completion_tokens = usage.get("completion_tokens", 0)
    cost = calculate_cost(effective_model, prompt_tokens, completion_tokens)

    # Store in cache + log
    asyncio.create_task(cache_svc.cache_store(db, messages, effective_model, body, response_json))
    await ratelimit.increment_token_usage(str(api_key.id), prompt_tokens + completion_tokens)
    await _log_request(db, api_key, model, effective_model, prompt_tokens, completion_tokens,
                       cost, latency_ms, provider_id=str(used_provider.id))

    # Update last_used_at
    api_key.last_used_at = datetime.now(timezone.utc)
    await db.commit()

    return response_json


async def _log_request(
    db: AsyncSession,
    api_key: ApiKey,
    model_requested: str,
    model_used: str,
    prompt_tokens: int,
    completion_tokens: int,
    cost_usd: float,
    latency_ms: int,
    cache_hit: bool = False,
    status: str = "success",
    error: str | None = None,
    provider_id: str | None = None,
):
    log = RequestLog(
        project_id=api_key.project_id,
        api_key_id=api_key.id,
        provider_id=provider_id,
        model_requested=model_requested,
        model_used=model_used,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        cost_usd=cost_usd,
        latency_ms=latency_ms,
        cache_hit=cache_hit,
        status=status,
        error_message=error,
    )
    db.add(log)
    await db.commit()
