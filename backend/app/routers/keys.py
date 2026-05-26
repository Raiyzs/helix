from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import ApiKey, Project, User
from app.routers.auth import current_user
from app.crypto import generate_api_key

router = APIRouter(prefix="/keys", tags=["api-keys"])


class KeyCreate(BaseModel):
    name: str
    project_id: str
    rate_limit_rpm: int = 60
    rate_limit_tpd: int = 1_000_000


class KeyOut(BaseModel):
    id: str
    name: str
    project_id: str
    key_prefix: str
    rate_limit_rpm: int
    rate_limit_tpd: int
    is_active: bool
    full_key: str | None = None  # only returned on creation


@router.get("", response_model=list[KeyOut])
async def list_keys(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    project_ids = (await db.execute(
        select(Project.id).where(Project.owner_id == user.id)
    )).scalars().all()
    result = await db.execute(select(ApiKey).where(ApiKey.project_id.in_(project_ids)))
    return [_out(k) for k in result.scalars()]


@router.post("", response_model=KeyOut, status_code=201)
async def create_key(
    body: KeyCreate,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    project = await db.get(Project, body.project_id)
    if not project or str(project.owner_id) != str(user.id):
        raise HTTPException(status_code=404, detail="Project not found")

    full_key, prefix, key_hash = generate_api_key()
    k = ApiKey(
        project_id=body.project_id,
        name=body.name,
        key_hash=key_hash,
        key_prefix=prefix,
        rate_limit_rpm=body.rate_limit_rpm,
        rate_limit_tpd=body.rate_limit_tpd,
    )
    db.add(k)
    await db.commit()
    await db.refresh(k)
    out = _out(k)
    out.full_key = full_key  # shown once
    return out


@router.delete("/{key_id}", status_code=204)
async def revoke_key(
    key_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    k = await db.get(ApiKey, key_id)
    if not k:
        raise HTTPException(status_code=404)
    project = await db.get(Project, k.project_id)
    if not project or str(project.owner_id) != str(user.id):
        raise HTTPException(status_code=403)
    k.is_active = False
    await db.commit()


def _out(k: ApiKey) -> KeyOut:
    return KeyOut(
        id=str(k.id), name=k.name, project_id=str(k.project_id),
        key_prefix=k.key_prefix, rate_limit_rpm=k.rate_limit_rpm,
        rate_limit_tpd=k.rate_limit_tpd, is_active=k.is_active,
    )
