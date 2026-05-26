from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models import Project, User
from app.routers.auth import current_user

router = APIRouter(prefix="/projects", tags=["projects"])


class ProjectCreate(BaseModel):
    name: str
    description: str | None = None
    budget_limit_usd: float | None = None


class ProjectOut(BaseModel):
    id: str
    name: str
    description: str | None
    budget_limit_usd: float | None

    model_config = {"from_attributes": True}


@router.get("", response_model=list[ProjectOut])
async def list_projects(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Project).where(Project.owner_id == user.id))
    return [ProjectOut(id=str(p.id), name=p.name, description=p.description,
                       budget_limit_usd=p.budget_limit_usd) for p in result.scalars()]


@router.post("", response_model=ProjectOut, status_code=201)
async def create_project(
    body: ProjectCreate,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    p = Project(owner_id=user.id, name=body.name, description=body.description,
                budget_limit_usd=body.budget_limit_usd)
    db.add(p)
    await db.commit()
    await db.refresh(p)
    return ProjectOut(id=str(p.id), name=p.name, description=p.description,
                      budget_limit_usd=p.budget_limit_usd)


@router.delete("/{project_id}", status_code=204)
async def delete_project(
    project_id: str,
    user: User = Depends(current_user),
    db: AsyncSession = Depends(get_db),
):
    p = await db.get(Project, project_id)
    if not p or str(p.owner_id) != str(user.id):
        raise HTTPException(status_code=404)
    await db.delete(p)
    await db.commit()
