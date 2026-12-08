# SuvidhaAI Backend

Python + FastAPI backend for SuvidhaAI, split across three team members by user-journey slice.

## Current project status

**Phase 1 (foundation) is complete.** The backend runs end-to-end via Docker
Compose: FastAPI application, PostgreSQL 16 with the `pgvector` extension,
Redis, Alembic migrations, and a working `/api/v1/health` check that pings
both the database and Redis. Test fixtures with per-test transactional
rollback are in place. **Phase 2** (application lifecycle, document
verification, voice transcription, CSC services, and the corresponding
models/API routes) is under active development — see
[Current development progress](#current-development-progress).

## Work split

- **Member 1 — Identity & Access**: auth, profile, admin panel.
- **Member 2 — Scheme Discovery**: scheme database, semantic search, matching engine, data ingestion.
- **Member 3 — Applications, Voice, Infrastructure**: application lifecycle, letter generation, document verification endpoint, voice transcription, Docker, Alembic, deployment.

## Tech stack

- Python 3.11+
- FastAPI
- PostgreSQL 16 with pgvector extension
- Redis 7
- SQLAlchemy 2.0 (typed `Mapped[]` style) + Alembic
- Docker Compose for local development

## Prerequisites

- Docker and Docker Compose (v2 CLI plugin — `docker compose ...`)
- Python 3.11+ (only needed if running tests or the app outside Docker)
- Git

## Local development setup

1. Copy the env template and adjust if needed:
   ```
   cp .env.example .env
   ```
2. Follow [Docker Compose commands](#docker-compose-commands) to start the stack, then
   [Alembic migration commands](#alembic-migration-commands) to apply migrations.

## Docker Compose commands

All commands assume you're in `backend/`.

```
# Start Postgres, Redis, the API, and Adminer (detached)
docker compose -f docker/docker-compose.yml up -d

# Rebuild the backend image after dependency or code changes
docker compose -f docker/docker-compose.yml build backend

# View logs
docker compose -f docker/docker-compose.yml logs -f backend

# Check container status
docker compose -f docker/docker-compose.yml ps

# Stop the stack (add -v to also delete the Postgres volume)
docker compose -f docker/docker-compose.yml down
```

## Alembic migration commands

Run inside the backend container so it uses the container's DB connection:

```
# Apply all migrations (currently: creates the pgvector extension)
docker compose -f docker/docker-compose.yml exec backend alembic upgrade head

# Check the current migration version
docker compose -f docker/docker-compose.yml exec backend alembic current

# Roll back one migration
docker compose -f docker/docker-compose.yml exec backend alembic downgrade -1

# Generate a new migration from model changes (Phase 2, once models exist)
docker compose -f docker/docker-compose.yml exec backend alembic revision --autogenerate -m "description"
```

## Running the backend

Once the stack is up and migrations are applied, the API is at
`http://localhost:8000`. Check it's alive:

```
curl http://localhost:8000/api/v1/health
```

Expect `{"status": "ok", "db": "ok", "redis": "ok", "model_loaded": false}`.
(`model_loaded` reflects the Whisper voice model, wired up in Phase 2.)

## Running tests

Tests need Postgres + Redis reachable (see Docker Compose commands above) and
run against a separate `<POSTGRES_DB>_test` database that's created
automatically — your dev database is never touched.

```
pip install -r requirements.txt
pytest
```

## Accessing Adminer

Adminer (a DB browser) is available at `http://localhost:8080` once the stack
is running:

- System: `PostgreSQL`
- Server: `postgres`
- Username / Password / Database: from your `.env` (`POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB`)

## Voice in production

Nothing is deployed yet. This section is what the voice routes
(`POST /voice/transcribe`, `POST /voice/speak`) need on the planned server:
a Hostinger KVM VPS with Caddy in front. `example.com` below is a placeholder.

### Real client address behind Caddy

Both voice routes are public and limited per client IP (40 transcriptions and
120 spoken sentences per 10 minutes). Behind Caddy every request reaches the
backend from Caddy's address, so without the setting below all users would
share one limit.

- Caddy puts the address it saw into `X-Forwarded-For`. By default it discards
  any value the client sent in that header.
- uvicorn uses that header only when the connection comes from an address in
  `FORWARDED_ALLOW_IPS` (in `.env`). From any other address the header is
  ignored. Never set it to `*`.
- With several addresses in the header, the last one that is not a trusted
  proxy is used, so a client cannot choose its own address.
- This also makes the IPs in the auth audit log the real ones.

Two ways to run Caddy:

| Caddy runs | Ports | `FORWARDED_ALLOW_IPS` |
|---|---|---|
| on the host (apt/systemd), `reverse_proxy 127.0.0.1:8000` | add `-f docker/docker-compose.prod.yml`: every port is bound to 127.0.0.1 | `172.28.0.0/24` (the range that file gives the compose network) |
| as a service in this compose project, `reverse_proxy backend:8000` | publish only Caddy's 80 and 443; remove the other `ports:` | `172.28.0.0/24`, with the same `networks:` block as in the prod file |

Minimal Caddyfile for the first case:

```
api.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Check it after deploying: send 41 transcriptions from one phone; the 41st must
answer 429 while a second phone on another network still gets 200. In
`docker compose logs backend`, the address at the start of each request line
must be the caller's public IP, not `172.28.0.x`.

If another proxy or CDN (Cloudflare) is put in front of Caddy, Caddy needs
`trusted_proxies` for it; otherwise every user shares the CDN's address again.

### Speech model

`VOICE_MODEL_SIZE=large-v3-turbo` is the only model that writes Hindi, Marathi
and Gujarati correctly (`reports/voice_eval.md`). One sentence is decoded at a
time, on every core. Measured on a laptop CPU with a 7-second sentence:

| CPU threads | Time per sentence | Memory (peak, speech model only) |
|---|---|---|
| 8 | 8-13 s | about 2 GB |
| 4 | about 14 s | about 2 GB |
| 2 | 22 s (Hindi), 28 s (Gujarati) | 1.9 GB |
| 1 | 36 s (Hindi), 53 s (Gujarati) | 1.9 GB |

A VPS core is usually slower than a laptop core, so read these as best cases.
On a 1 vCPU server the model fits in 4 GB but a transcription takes about a
minute and the rest of the API is slow while it runs. The browser's own speech
recognition then has to stay the main path (see below).

The models are downloaded on first start (speech 1.6 GB, embeddings 0.5 GB)
into `/home/appuser/.cache/huggingface`, which is the named volume
`model_cache`. Rebuilding or recreating the container keeps them. Only
`docker compose down -v` or `docker volume rm docker_model_cache` deletes them.

### Spoken output provider

`app/services/tts_service.py` gets audio from a provider and caches it in Redis
for 24 hours (text up to 500 characters), shared by all workers and kept across
restarts. If Redis is down, speech still works without the cache.

The provider today is gTTS: free, no key, but an unofficial Google Translate
endpoint with no SLA that Google can block or change. To replace it, write a
class with `name` and `synthesize(text, lang) -> bytes` (MP3) and assign it to
`provider` in that file. Options, prices as found on 8 Dec 2026 (check the
provider's page before deciding):

| Provider | Hindi / Marathi / Gujarati | Cost | Notes |
|---|---|---|---|
| Google Cloud Text-to-Speech | all three | Standard voices about US$4 per 1M characters, first 4M per month free; Neural2 about US$16 per 1M, first 1M free; Chirp 3 HD about US$30 per 1M | Official, SLA. Needs a Google Cloud account with billing. Whether Marathi and Gujarati have Standard/WaveNet voices or only Chirp 3 HD must be checked in the voice list. |
| Azure AI Speech (neural voices) | all three (to be confirmed in the voice list) | about US$15-16 per 1M characters; free tier 0.5M per month | Official, SLA, India regions. Price not confirmed today: the pricing page needs a sign-in. |
| Sarvam AI Bulbul | all three (11 Indian languages) | Rs 15 (v2) to Rs 30 (v3) per 10,000 characters, so Rs 1,500-3,000 per 1M; Rs 1,000 free credit | Indian company, voices made for Indian languages. v3 price is marked beta. |

1M characters is roughly 10,000 spoken bot messages. Repeated messages come
from the Redis cache and are not billed again.

### Voice input in the browser (`NEXT_PUBLIC_VOICE_INPUT`)

A frontend setting, read when the frontend is **built** (`next build`), not at
run time: changing it needs a rebuild.

| Value | Behaviour |
|---|---|
| not set (default) | Chrome, Edge and Safari use the browser's own speech recognition: words appear while speaking, no load on this server. The audio goes to the browser vendor's speech service. If that service is missing or fails (Firefox, a network that blocks it), the page records the audio and sends it to `POST /voice/transcribe`. |
| `server` | The browser's recognition is never used. All audio goes to `POST /voice/transcribe` and stays on this server. |

When the browser's service fails with nothing heard, the page starts recording
for the server by itself and the user speaks the sentence again; the browser
service is not tried again until the page is reloaded.

Microphone access needs HTTPS, so the frontend must be served over HTTPS
(Caddy does this), and its origin must be in `CORS_ORIGINS`.

### Deployment checklist for voice

1. On the VPS, add 2 GB of swap if it has 4 GB of RAM or less.
2. Copy `.env.example` to `.env`; set the secrets, `ENVIRONMENT=production`,
   `DEBUG=false`, `CORS_ORIGINS=https://<frontend domain>`,
   `VOICE_MODEL_SIZE` and `FORWARDED_ALLOW_IPS=172.28.0.0/24`.
3. Start with both compose files:
   `docker compose -f docker/docker-compose.yml -f docker/docker-compose.prod.yml up -d --build`
4. Wait for the first start (it downloads 2.1 GB of models), then check
   `curl http://127.0.0.1:8000/api/v1/health`: `model_loaded` and
   `embedding_model_loaded` must be `true`.
5. Run `docker compose ... restart backend` and check the log: the models must
   load without downloading again.
6. Point Caddy at `127.0.0.1:8000` and check `https://api.example.com/api/v1/health`.
7. From outside the server, check that ports 8000, 6379, 5433 and 8080 do not answer.
8. Check the per-IP limit as described under "Real client address behind Caddy".
9. Build the frontend with `NEXT_PUBLIC_API_URL=https://api.example.com/api/v1`
   and the chosen `NEXT_PUBLIC_VOICE_INPUT`.
10. On a phone over mobile data: speak one sentence in Hindi, Marathi and
    Gujarati in Chrome, press a Listen button, then do the same in Firefox
    (server path) and note the time it takes.
11. Check that the server can reach Google (`POST /voice/speak` answers 200,
    not 502) for as long as gTTS is the provider.

## Project structure

```
backend/
├── app/
│   ├── main.py          # FastAPI app factory, CORS, /api/v1/health
│   ├── config.py        # Pydantic Settings (env-driven config)
│   ├── core/
│   │   └── logging.py   # Logging setup
│   └── db/
│       ├── session.py   # SQLAlchemy engine + SessionLocal + get_db
│       └── base.py      # Declarative base (model imports land here in Phase 2)
├── alembic/              # Migrations (env.py wired to app config + models)
├── docker/               # Dockerfile + docker-compose.yml
├── scripts/
│   └── create_admin.py  # Admin-creation CLI (blocked on Member 1's User model)
├── tests/
│   ├── conftest.py       # DB + TestClient fixtures, per-test rollback
│   └── test_health.py
├── .env.example
├── pytest.ini
└── requirements.txt
```

Model files (`app/models/`), services (`app/services/`), schemas
(`app/schemas/`), and versioned API routers (`app/api/v1/`) don't exist yet —
they're Phase 2 work.

## Current development progress

**Phase 1 — foundation (complete):** dependencies, env config, Docker
Compose (Postgres+pgvector, Redis, backend, Adminer), DB session and
declarative base, FastAPI app with health check, Alembic initialized with
the pgvector extension migration, admin-creation script skeleton, and test
fixtures.

**Phase 2 — feature code (in progress):** application lifecycle state
machine, letter generation, document verification, voice transcription, and
CSC services — along with their models, schemas, and API routes. This phase
is gated on Members 1 and 2 merging their model column definitions into
`app/db/base.py`.

