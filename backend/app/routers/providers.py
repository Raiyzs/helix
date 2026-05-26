from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import Provider, User
from app.routers.auth import current_user
from app.crypto import encrypt, decrypt

router = APIRouter(prefix="/providers", tags=["providers"])


class ProviderCreate(BaseModel):
    name: str
    provider_type: str  # openai | anthropic | custom
    base_url: str
    api_key: str
    models: list[str] = []
    priority: int = 100


class ProviderOut(BaseModel):
    id: str
    name: str
    provider_type: str
    base_url: str
    models: list[str]
    is_active: bool
    priority: int


@router.get("", response_model=list[ProviderOut])
async def list_providers(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Provider).where(Provider.owner_id == user.id).order_by(Provider.priority))
    return [_out(p) for p in result.scalars()]


@router.post("", response_model=ProviderOut, status_code=201)
async def create_provider(
    body: ProviderCreate,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    p = Provider(
        owner_id=user.id,
        name=body.name,
        provider_type=body.provider_type,
        base_url=body.base_url,
        api_key_encrypted=encrypt(body.api_key),
        models=body.models,
        priority=body.priority,
    )
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return _out(p)


@router.patch("/{provider_id}/toggle", response_model=ProviderOut)
async def toggle_provider(
    provider_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    p = await db.get(Provider, provider_id)
    if not p or str(p.owner_id) != str(user.id):
        raise HTTPException(status_code=404)
    p.is_active = not p.is_active
    await db.commit()
    return _out(p)


@router.delete("/{provider_id}", status_code=204)
async def delete_provider(
    provider_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    p = await db.get(Provider, provider_id)
    if not p or str(p.owner_id) != str(user.id):
        raise HTTPException(status_code=404)
    await db.delete(p)
    await db.commit()


def _out(p: Provider) -> ProviderOut:
    return ProviderOut(
        id=str(p.id), name=p.name, provider_type=p.provider_type,
        base_url=p.base_url, models=p.models or [], is_active=p.is_active, priority=p.priority,
    )
