from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.exc import ProgrammingError

from app.config import settings
from app.database import engine, Base
from app.routers import proxy, auth, projects, providers, keys, metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Each statement in its own transaction so one failure doesn't block the rest
    for stmt in [
        "CREATE EXTENSION IF NOT EXISTS vector",
        # tables created below
    ]:
        try:
            async with engine.begin() as conn:
                await conn.execute(text(stmt))
        except Exception:
            pass

    async with engine.begin() as conn:
        await conn.run_sync(lambda c: Base.metadata.create_all(c, checkfirst=True))

    for stmt in [
        "CREATE INDEX IF NOT EXISTS ix_request_logs_project_created ON request_logs (project_id, created_at)",
        "CREATE INDEX IF NOT EXISTS ix_request_logs_created_at ON request_logs (created_at)",
    ]:
        try:
            async with engine.begin() as conn:
                await conn.execute(text(stmt))
        except Exception:
            pass

    yield
    await engine.dispose()


app = FastAPI(
    title="Helix AI Gateway",
    description="Self-hosted AI API gateway with semantic caching and smart routing",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(proxy.router)
app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(providers.router)
app.include_router(keys.router)
app.include_router(metrics.router)


@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}
