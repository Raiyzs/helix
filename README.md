# ⬡ Helix — Self-hosted AI API Gateway

**One endpoint. Every model. Zero waste.**

Helix is a drop-in OpenAI-compatible proxy that sits between your apps and AI providers. It adds semantic caching, smart routing, cost tracking, and rate limiting — without touching your application code.

```
Your app  →  https://your-helix.com/v1/chat/completions  →  OpenAI / Anthropic / Groq / ...
```

## Features

| Feature | Description |
|---|---|
| **Semantic cache** | Cosine-similarity matching (pgvector). Identical meaning = cache hit. Saves 30–60% on costs. |
| **Smart routing** | Rule-based: route `gpt-4*` to OpenAI, short requests to Groq, fallback on error. |
| **Multi-provider** | OpenAI, Anthropic (auto-translated), Groq, Together, Deepseek, any OpenAI-compatible endpoint. |
| **Cost tracking** | Real-time per-project, per-model breakdown. Token accounting with live pricing table. |
| **Rate limiting** | Per-key RPM + TPD via Redis sliding window. Returns `Retry-After` header. |
| **Dashboard** | Web UI for analytics, providers, API keys, request log. |
| **Self-hosted** | One command. Your data never leaves your infra. |

## Quick start

```bash
git clone https://github.com/you/helix
cd helix
cp .env.example .env
# Edit .env: set a strong SECRET_KEY
make up
```

Dashboard: http://localhost:3000  
API endpoint: http://localhost:8000/v1

## Usage

Replace your OpenAI base URL:

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8000/v1",
    api_key="hx-sk-your-key-here",  # issued from the dashboard
)

response = client.chat.completions.create(
    model="gpt-4o",   # routed to your configured provider
    messages=[{"role": "user", "content": "Hello"}],
)
```

Works with **any OpenAI-compatible client**: LangChain, LlamaIndex, OpenAI SDKs (Python/JS/Go/etc.).

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                      Helix Gateway                      │
│                                                         │
│  Request → Auth → Rate Limit → Semantic Cache           │
│              ↓ (miss)                                   │
│           Router (rules engine + fallback)              │
│              ↓                                          │
│         Provider Proxy (async, streaming)               │
│              ↓                                          │
│         Cost Log + Cache Store → PostgreSQL             │
└─────────────────────────────────────────────────────────┘
         ↑                              ↑
    Redis (rate limits)         pgvector (embeddings)
```

**Semantic cache** uses `BAAI/bge-small-en-v1.5` (via fastembed, runs locally, ~130MB, ONNX).  
First run downloads the model; subsequent starts use the cached volume.

## Database schema

```
users          — accounts
projects       — logical grouping (e.g. "production", "staging")
api_keys       — hashed keys, rate limits, bound to a project
providers      — upstream AI providers, encrypted API keys
route_rules    — condition → target provider + model override
request_logs   — every request: tokens, cost, latency, cache_hit
cache_entries  — stored responses + 384-dim embeddings
```

## Routing rules

Configure via dashboard or directly in DB. Rules are evaluated in priority order.

```json
{
  "condition": { "model_prefix": "gpt-4" },
  "target_provider": "openai-prod",
  "fallback_provider": "groq-fallback"
}
```

Condition fields: `model_prefix`, `model`, `max_tokens_lt`, `max_tokens_gte`.

## Environment variables

| Var | Default | Description |
|---|---|---|
| `SECRET_KEY` | — | JWT signing key (required) |
| `ENCRYPTION_KEY` | derived | Fernet key for provider API keys |
| `POSTGRES_PASSWORD` | `helix` | DB password |
| `CACHE_ENABLED` | `true` | Toggle semantic cache |
| `CACHE_SIMILARITY_THRESHOLD` | `0.95` | Cosine similarity cutoff (0–1) |
| `CACHE_TTL_HOURS` | `24` | Cache entry lifetime |

## Security

- Provider API keys encrypted at rest (Fernet/AES-128-CBC)
- Helix API keys stored as SHA-256 hashes only
- JWT auth for dashboard (7-day expiry)
- No request body stored in logs (tokens + cost only)
- All DB connections pooled, parameterized queries only

## Business model

| Tier | Price | Limits |
|---|---|---|
| **Open source** | Free | Self-hosted, unlimited |
| **Cloud Starter** | $29/mo | 500K requests, hosted |
| **Cloud Pro** | $99/mo | 5M requests, team auth, SLA |
| **Enterprise** | Custom | SSO, dedicated infra, audit log |

Cloud version adds: hosted deployment, team management, SSO, 99.9% SLA, automatic model pricing updates.

## Roadmap

- [ ] WebSocket streaming dashboard (live request feed)
- [ ] Prompt injection detection layer
- [ ] Cost budget alerts (email/webhook)
- [ ] OpenTelemetry export
- [ ] Model benchmarking (auto A/B test quality vs cost)
- [ ] Team/org support for cloud tier

## License

MIT
