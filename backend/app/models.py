import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Column, String, Boolean, Integer, Float, BigInteger,
    ForeignKey, DateTime, JSON, Text, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    projects = relationship("Project", back_populates="owner", cascade="all, delete-orphan")


class Project(Base):
    __tablename__ = "projects"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(Text)
    budget_limit_usd = Column(Float)  # monthly soft cap, null = unlimited
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner = relationship("User", back_populates="projects")
    api_keys = relationship("ApiKey", back_populates="project", cascade="all, delete-orphan")
    requests = relationship("RequestLog", back_populates="project")
    route_rules = relationship("RouteRule", back_populates="project", cascade="all, delete-orphan")

    __table_args__ = (UniqueConstraint("owner_id", "name"),)


class ApiKey(Base):
    __tablename__ = "api_keys"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    key_hash = Column(String(64), unique=True, nullable=False, index=True)
    key_prefix = Column(String(12), nullable=False)  # "hx-sk-XXXX" shown to user
    rate_limit_rpm = Column(Integer, default=60)
    rate_limit_tpd = Column(BigInteger, default=1_000_000)  # tokens per day
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    last_used_at = Column(DateTime(timezone=True))

    project = relationship("Project", back_populates="api_keys")


class Provider(Base):
    __tablename__ = "providers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    owner_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    provider_type = Column(String(50), nullable=False)  # openai, anthropic, custom
    base_url = Column(String(500), nullable=False)
    api_key_encrypted = Column(Text, nullable=False)
    models = Column(JSON, default=list)  # list of model IDs this provider supports
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=100)  # lower = higher priority
    created_at = Column(DateTime(timezone=True), default=utcnow)

    __table_args__ = (UniqueConstraint("owner_id", "name"),)


class RouteRule(Base):
    __tablename__ = "route_rules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    # condition: {"model_prefix": "gpt-4", "max_tokens_lt": 1000}
    condition = Column(JSON, default=dict)
    target_provider_id = Column(UUID(as_uuid=True), ForeignKey("providers.id", ondelete="SET NULL"))
    target_model = Column(String(100))  # optional model override
    fallback_provider_id = Column(UUID(as_uuid=True), ForeignKey("providers.id", ondelete="SET NULL"))
    priority = Column(Integer, default=100)
    is_active = Column(Boolean, default=True)

    project = relationship("Project", back_populates="route_rules")


class RequestLog(Base):
    __tablename__ = "request_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="SET NULL"))
    api_key_id = Column(UUID(as_uuid=True), ForeignKey("api_keys.id", ondelete="SET NULL"))
    provider_id = Column(UUID(as_uuid=True), ForeignKey("providers.id", ondelete="SET NULL"))
    model_requested = Column(String(100), nullable=False)
    model_used = Column(String(100))
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    cost_usd = Column(Float, default=0.0)
    latency_ms = Column(Integer)
    cache_hit = Column(Boolean, default=False)
    status = Column(String(20), default="success")  # success, error, ratelimited
    error_message = Column(Text)
    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)

    project = relationship("Project", back_populates="requests")

    pass  # indexes created via raw SQL in lifespan (IF NOT EXISTS)


class CacheEntry(Base):
    __tablename__ = "cache_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    messages_hash = Column(String(64), unique=True, nullable=False, index=True)
    messages_embedding = Column(Vector(384))
    model = Column(String(100), nullable=False)
    request_body = Column(JSON, nullable=False)
    response_body = Column(JSON, nullable=False)
    hit_count = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), default=utcnow)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)
