from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models import Provider, RouteRule
from app.crypto import decrypt


async def resolve_provider(
    db: AsyncSession,
    project_id: str,
    model: str,
    max_tokens: int | None,
) -> tuple[Provider, str] | None:
    """
    Returns (provider, effective_model) by evaluating route rules.
    Falls back to the lowest-priority active provider that claims this model.
    """
    rules_result = await db.execute(
        select(RouteRule)
        .where(
            RouteRule.project_id == project_id,
            RouteRule.is_active == True,
        )
        .order_by(RouteRule.priority)
    )
    rules = rules_result.scalars().all()

    for rule in rules:
        if _matches(rule.condition, model, max_tokens):
            provider = await db.get(Provider, rule.target_provider_id)
            if provider and provider.is_active:
                effective_model = rule.target_model or model
                return provider, effective_model

    # Default: find any provider that has this model listed
    providers_result = await db.execute(
        select(Provider)
        .where(Provider.is_active == True)
        .order_by(Provider.priority)
    )
    providers = providers_result.scalars().all()
    for p in providers:
        if not p.models or model in p.models or _model_matches_any(model, p.models):
            return p, model

    return None


async def get_fallback_provider(
    db: AsyncSession,
    project_id: str,
    model: str,
    exclude_provider_id: str,
) -> tuple[Provider, str] | None:
    providers_result = await db.execute(
        select(Provider)
        .where(Provider.is_active == True, Provider.id != exclude_provider_id)
        .order_by(Provider.priority)
    )
    for p in providers_result.scalars().all():
        if not p.models or model in p.models or _model_matches_any(model, p.models):
            return p, model
    return None


def build_provider_headers(provider: Provider) -> dict[str, str]:
    api_key = decrypt(provider.api_key_encrypted)
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    if provider.provider_type == "anthropic":
        headers = {
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
            "Content-Type": "application/json",
        }
    return headers


def _matches(condition: dict, model: str, max_tokens: int | None) -> bool:
    if not condition:
        return True
    if prefix := condition.get("model_prefix"):
        if not model.startswith(prefix):
            return False
    if exact := condition.get("model"):
        if model != exact:
            return False
    if (threshold := condition.get("max_tokens_lt")) and max_tokens is not None:
        if max_tokens >= threshold:
            return False
    if (threshold := condition.get("max_tokens_gte")) and max_tokens is not None:
        if max_tokens < threshold:
            return False
    return True


def _model_matches_any(model: str, provider_models: list[str]) -> bool:
    model_lower = model.lower()
    return any(m.lower() in model_lower or model_lower in m.lower() for m in provider_models)
