# Full Web Application Architecture Report

*Medical AI Platform -- Read-Only Technical Audit*

---


## 1. Executive Summary

The Medical AI Platform is a coursework project (SRH Berlin University of Applied Sciences, module BSDC-DEVDP-28A) that combines two independent clinical-AI pipelines behind one FastAPI backend and one Next.js 15 / React 19 frontend: (1) a chest X-ray triage classifier (NORMAL / PNEUMONIA / TUBERCULOSIS) built on transfer-learned CNNs with Grad-CAM explainability, and (2) a laboratory-report analysis stack that performs OCR, rule-based NLP marker extraction, clinical reasoning, and a retrieval-augmented chat assistant. Both pipelines share a single Postgres database, a single JWT-based auth system, and a single React application shell.

The codebase is compact (~3,450 backend lines in app/, ~3,590 frontend TypeScript/TSX lines) and generally well-factored at the module level -- the OCR/NLP pipeline in particular is cleanly staged and every request-time module is small and single-purpose. The project is pre-production: git history is a single squashed commit, there is no CI/CD, no automated test suite exists anywhere in the repository, there is no Dockerfile for either application tier (only Postgres is containerized), and the working tree at the time of this audit contains an in-progress, uncommitted change set that adds authentication to the previously-open radiology endpoints plus a new client-side route guard.

Headline findings, in order of severity:

1. Real, non-synthetic-looking patient file names (e.g. "ALI MIRZAI.pdf", "Mostafa.pdf") are present in the local runtime upload directories (backend/uploads/, data/uploads/). These directories are correctly excluded from git, but the files sit unencrypted on local disk with no access controls of their own -- a PHI-handling risk independent of version control.
2. The JWT signing secret has a hardcoded source-controlled fallback ("change-me-in-production-medical-ai-secret" in backend/app/core/security.py:9) and the real backend/.env on disk does not currently set JWT_SECRET_KEY -- meaning the running backend is, right now, signing tokens with a secret visible to anyone who reads the source.
3. There is no real vector database for the RAG chat feature (a Postgres JSONB column, brute-force scanned) and its embedding step silently degrades to a non-semantic hash function whenever sentence-transformers is unavailable, with no signal surfaced to the end user.
4. A confirmed data-integrity bug in the radiology ML pipeline: backend/models/radiology/metadata.json currently describes the wrong architecture ("densenet121") for the checkpoint actually being served (best.pt is a ResNet50), because the Shenzhen retraining script writes metadata unconditionally even when the new candidate model is rejected.
5. Several UI elements simulate state that does not reflect the backend: a fake multi-stage "processing" animation during lab-report upload, a hardcoded "Neural engine online" status pill on the dashboard, and a health-score widget that displays a fabricated 72/100 when no real score exists.

None of these findings were changed as part of this engagement -- this document is a read-only report. Each is discussed in full in the relevant numbered section below, with file and line references throughout.


## 2. High-Level Architecture

The system is a classic three-tier web application with two bolted-together AI subsystems. The frontend is a Next.js single-page application that talks to the FastAPI backend exclusively over JSON/REST and Server-Sent Events (SSE); the backend owns all business logic, persistence, and ML inference; Postgres is the only stateful shared service. There is no message queue, no background job runner, no cache layer (e.g. Redis), and no reverse proxy/API gateway in the stack as committed -- both dev servers (uvicorn, next dev) are expected to be run directly on the host.

```mermaid
graph TB
    subgraph Client["Browser"]
        FE["Next.js 15 / React 19 SPA<br/>(App Router, \"(os)\" route group)"]
    end

    subgraph API["FastAPI Backend (uvicorn, single process)"]
        AUTH["/auth/*<br/>JWT issuance"]
        UPLOAD["/upload-report<br/>lab report pipeline"]
        HIST["/reports, /patients"]
        CHAT["/chat, /chat/stream<br/>RAG assistant (SSE)"]
        RAD["/radiology/*<br/>CNN triage pipeline"]
    end

    subgraph OfflineML["Offline / Training-time (not called by API)"]
        TRAIN["backend/ai/train.py,<br/>shenzhen_pipeline.py"]
        DATASETS["datasetMR/ (13+ GB images)"]
    end

    DB[(PostgreSQL 16<br/>docker-compose)]
    DISK[("Local disk<br/>data/uploads, data/radiology,<br/>backend/models/radiology")]
    OPENAI["OpenAI API<br/>(optional, OPENAI_API_KEY)"]
    TESS["Tesseract OCR<br/>(local binary)"]

    FE -->|fetch + Bearer JWT| AUTH
    FE -->|fetch + Bearer JWT| UPLOAD
    FE -->|fetch + Bearer JWT| HIST
    FE -->|fetch + Bearer JWT + SSE| CHAT
    FE -->|fetch + Bearer JWT| RAD

    UPLOAD --> TESS
    UPLOAD --> DB
    UPLOAD --> DISK
    CHAT --> DB
    CHAT -.optional.-> OPENAI
    RAD --> DISK
    RAD --> DB
    HIST --> DB
    AUTH --> DB

    TRAIN --> DATASETS
    TRAIN -.produces.-> DISK
```

Two things are structurally notable. First, the radiology (imaging) and lab-report (text/OCR) pipelines are deliberately additive and non-overlapping by design -- docs/RADIOLOGY_ARCHITECTURE.md states explicitly that the radiology module must not touch the existing /upload-report contract, and in practice they share only the users table and the FastAPI app instance, each writing to its own table (reports vs. radiology_studies) and its own disk directory (data/uploads vs. data/radiology). Second, the "offline ML" tree (backend/ai/*, backend/training/*, datasetMR/) is entirely decoupled from the live request path -- it is invoked manually via CLI scripts to produce a checkpoint file (best.pt) that the API loads at inference time; there is no automatic or scheduled retraining.


## 3. Complete Folder Structure Overview

```text
medical-ai-platform/
|-- backend/
|   |-- app/                      # Live FastAPI application (the API tier)
|   |   |-- main.py                # App factory, CORS, routers, /health
|   |   |-- core/                  # security.py (JWT/bcrypt), deps.py (auth DI)
|   |   |-- database/              # db.py (engine), session.py (get_db), schema.py (DDL)
|   |   |-- models/                # SQLAlchemy ORM: user, patient, report, radiology_study
|   |   |-- routes/                # auth, upload, history, patients, chat
|   |   |-- radiology/             # routes.py + service.py (CNN pipeline glue)
|   |   |-- ocr/                   # pdf/image extraction, hybrid OCR pipeline
|   |   |-- nlp/                   # lab-marker parsing, clinical reasoning, severity
|   |   |-- ai/                    # RAG: embeddings, vector_store, rag.py, NER
|   |-- ai/                        # OFFLINE: CNN model/train/predict/dataset tooling
|   |-- training/                  # OFFLINE: unfinished ClinicalBERT NER scaffold
|   |-- models/radiology/          # Model artifacts (best.pt ~90MB, metadata, runs/)
|   |-- uploads/                   # STALE legacy upload dir (unreferenced by code)
|   |-- scripts/dev_server.sh      # Local dev launcher
|   |-- create_tables.py, migrate_phase3.py   # Hand-rolled migration helpers
|   |-- requirements*.txt          # base / lite / radiology dependency sets
|-- frontend/
|   |-- src/
|   |   |-- app/                   # Next.js App Router pages, incl. (os) route group
|   |   |-- components/            # shell, navbar, sidebar, ai-chat, ai-results,
|   |   |                          #   radiology, charts, history, ui, upload
|   |   |-- providers/              # auth-provider, reports-provider (React Context)
|   |   |-- hooks/                  # useReports.ts
|   |   |-- lib/                    # api.ts, auth.ts, radiology-api.ts, constants, utils
|   |   |-- types/                  # medical.ts, radiology.ts
|   |   |-- styles/                 # theme.css (design tokens, glass/glow effects)
|   |-- public/                    # Unused create-next-app boilerplate SVGs
|-- data/                          # RUNTIME data (gitignored): uploads/, radiology/
|-- datasetMR/                     # ML datasets + versioned manifests (gitignored, ~13GB)
|-- docs/                          # Project's own radiology architecture reports
|-- proposal/                      # Academic proposal (md/pdf) + its own fpdf2 build script
|-- documentation/                 # <- this report is written here
|-- docker-compose.yml             # Postgres only -- no app-tier containers
|-- README.md
```

| Top-level area | Role | Tracked in git? |
| --- | --- | --- |
| backend/app/ | Live API surface | Yes |
| backend/ai/, backend/training/ | Offline ML tooling | Yes (code); checkpoints partially ignored |
| backend/models/radiology/ | Model artifacts | *.pt ignored; json/png tracked |
| backend/uploads/, data/uploads/, data/radiology/ | Runtime file storage | Ignored |
| datasetMR/ | Training image corpora + versions | Ignored (~13 GB on disk) |
| frontend/src/ | Next.js application | Yes |
| docs/, proposal/ | Project-authored design & academic docs | Yes |
| .idea/, *.iml, .claude/ | IDE / tooling artifacts | Ignored (.idea, *.iml); .claude tracked |


## 4. Frontend Architecture


### 4.1 Stack

| Layer | Choice | Notes |
| --- | --- | --- |
| Framework | Next.js ^15.3.0, App Router | frontend/next.config.ts, frontend/package.json |
| UI library | React 19.2.4 / react-dom 19.2.4 | Exact-pinned, not caret |
| Language | TypeScript ^5, strict mode | frontend/tsconfig.json |
| Styling | Tailwind CSS v4 (CSS-first config) | No tailwind.config.* file; @import "tailwindcss" in globals.css |
| Animation | framer-motion ^12.40.0 | Used on nearly every component |
| Icons | lucide-react ^1.16.0 | Version string is unusually high for this package; worth a registry sanity check |
| Lint | eslint ^9 + eslint-config-next | Stock next/core-web-vitals + next/typescript, no custom rules |


### 4.2 Application shell & composition

src/app/layout.tsx (root) only wires fonts/metadata. src/app/(os)/layout.tsx renders AppShell, the real composition root: AuthProvider -> ReportsProvider -> {AmbientBackground, Sidebar, Navbar + RouteGuard-gated page content}. AppShell and the new RouteGuard component are both part of the currently uncommitted change set (see Section 9).


### 4.3 Design language

The UI commits to a dark "sci-fi clinical HUD" aesthetic: near-black background, glassmorphism (backdrop-blur, translucent borders), a cyan/violet/emerald accent triad for AI/positive states and a red/amber/orange triad for risk severity, pulsing ambient glow orbs, scan-line and shimmer-text effects, and staggered entrance animation on almost every card. Design tokens live in src/styles/theme.css as CSS custom properties (--glass-bg, --ai-cyan, --risk-critical, etc.); prefers-reduced-motion is respected for the decorative animations (globals.css).


### 4.4 Build/lint configuration

- tsconfig.json: strict: true, target ES2017, moduleResolution "bundler", path alias @/* -> src/*.
- next.config.ts only configures images.remotePatterns to allow next/image to load http(s)://localhost:8000/radiology/** in dev -- no redirects, headers, CSP, or custom output mode.
- frontend/AGENTS.md (and CLAUDE.md, a one-line @AGENTS.md include) instructs AI coding agents that this Next.js version differs from their training data and to consult node_modules/next/dist/docs/ before writing code -- a project-specific guardrail for AI-assisted development, not end-user documentation.
- frontend/README.md is the unmodified create-next-app boilerplate; it was not updated to describe the actual product, unlike the root README.md.


## 5. Backend Architecture


### 5.1 Bootstrap

backend/app/main.py builds the app via create_app() (main.py:27-72). It configures logging from LOG_LEVEL, instantiates FastAPI(title="Medical AI Platform API", version="2.0.0"), registers a startup event (the deprecated @app.on_event("startup") style, not the lifespan context manager) that calls ensure_phase3_schema() on every boot, adds CORSMiddleware restricted to a single configurable FRONTEND_ORIGIN (default http://localhost:3000) with allow_credentials=True / allow_methods=["*"] / allow_headers=["*"], and includes six routers (auth, upload, history, chat, patients, radiology). GET /health (main.py:55-70) reports a static feature list plus a lazily imported radiology model-status block that degrades to {"model_loaded": False} if torch/radiology deps are missing, rather than crashing app startup.


### 5.2 Layering

| Layer | Location | Responsibility |
| --- | --- | --- |
| Routing | app/routes/*.py, app/radiology/routes.py | HTTP concerns, auth dependency injection, request/response shaping |
| Service/business logic | app/radiology/service.py, app/nlp/engine.py | Orchestrates OCR -> NLP -> persistence -> RAG indexing |
| Domain pipelines | app/ocr/*, app/nlp/*, app/ai/* | OCR extraction, rule-based lab interpretation, RAG |
| Persistence | app/database/*, app/models/* | SQLAlchemy 2.0 engine/session, declarative ORM models |
| Offline ML | backend/ai/*, backend/training/* | Training, evaluation, dataset versioning (not called by the API) |

There is no repository/DAO abstraction layer -- route functions query the ORM directly via Depends(get_db). There is no separate "controller" class layer either; FastAPI route functions serve that role directly. This is an appropriately thin architecture for the project's size, though it does mean authorization/ownership filtering logic (user_id == user.id) is repeated inline in every route rather than centralized.


### 5.3 Error handling

No custom app.exception_handler(...) registrations exist; FastAPI's default HTTPException-to-JSON behavior is relied on throughout. The dominant pattern is explicit raise HTTPException(status_code, detail) at the point of failure: 400 for bad input/duplicate email/unsupported file type, 401/403 for auth failures, 404 for not-found-or-not-owned resources, 503 specifically for a missing ML checkpoint (FileNotFoundError in app/radiology/routes.py:51-55), and 500 with a translated, actionable message for DB connectivity failures (app/routes/upload.py:90-99). One inconsistency: app/routes/patients.py:43 parses a path-param UUID with no try/except (uuid.UUID(patient_id)), unlike the equivalent, correctly-guarded pattern in app/routes/chat.py:73-76 -- a malformed UUID there will surface as an unhandled 500 instead of a clean 400.


## 6. Database Overview

Engine: PostgreSQL 16 (docker-compose.yml), accessed via SQLAlchemy 2.0 (postgresql+psycopg2 dialect). There is no Alembic and no migration history table -- schema evolution is done via idempotent, hand-written raw SQL in app/database/schema.py:ensure_phase3_schema(), which runs automatically on every application startup (wired from app/main.py:36-37) and is also runnable standalone via backend/migrate_phase3.py. A separate helper, backend/create_tables.py, uses the ORM's Base.metadata.create_all() for a subset of tables (Report, Patient, DocumentChunk -- notably not User or RadiologyStudy).

> **Note.** Bootstrap ordering risk: schema.py never contains a CREATE TABLE reports statement; it only ALTERs an assumed-existing reports table. A genuinely fresh database therefore needs create_tables.py run before (or instead of relying solely on) the auto-run ensure_phase3_schema(), or the startup ALTER TABLE statements will fail.


### 6.1 Entity-relationship model

```mermaid
erDiagram
    USERS ||--o{ REPORTS : owns
    USERS ||--o{ RADIOLOGY_STUDIES : owns
    PATIENTS ||--o{ REPORTS : "is subject of"
    REPORTS ||--o{ DOCUMENT_CHUNKS : "chunked into"

    USERS {
        uuid id PK
        varchar email UK
        varchar hashed_password
        varchar full_name
        boolean is_active
        timestamptz created_at
    }
    PATIENTS {
        uuid id PK
        varchar display_name
        varchar external_id
        jsonb meta
        timestamptz created_at
    }
    REPORTS {
        uuid id PK
        uuid user_id FK "NOT NULL"
        uuid patient_id FK "nullable"
        varchar filename
        text extracted_text
        jsonb ai_result
        jsonb extraction_meta
        timestamptz created_at
    }
    DOCUMENT_CHUNKS {
        uuid id PK
        uuid report_id "indexed, no formal FK"
        text content
        jsonb embedding
        int chunk_index
        timestamptz created_at
    }
    RADIOLOGY_STUDIES {
        uuid id PK
        uuid user_id FK "NOT NULL"
        varchar filename
        varchar diagnosis
        float confidence
        jsonb ai_result
        varchar heatmap_path
        varchar image_path
        varchar model_version
        timestamptz created_at
    }
```

Notable asymmetry: radiology_studies links only to users, not to patients -- chest X-ray studies are user-scoped but not patient-scoped, whereas lab reports are both. document_chunks.report_id is an indexed plain column, not a declared SQLAlchemy ForeignKey (unlike reports.user_id/patient_id and radiology_studies.user_id, which are true FKs). No SQLAlchemy relationship() back-references are declared on any model -- all joins/traversals are written by hand as explicit select().where() queries in route code. All four model files import a shared Base from app/models/report.py rather than a dedicated base module, a minor structural smell (report.py doubles as the ORM base module).


### 6.2 Vector storage caveat

DocumentChunk.embedding is a plain Postgres JSONB array, not a native vector type (no pgvector extension, no dedicated vector database). Similarity search (app/ai/vector_store.py:search()) pulls every chunk row for a report into Python and computes cosine similarity in a loop -- O(n) per query, acceptable at current per-report chunk volumes but not an index-backed vector-search architecture despite being described as a "vector store" in code comments.


## 7. API Documentation

All endpoints are under the FastAPI app defined in backend/app/main.py. Base path is unprefixed except where noted.

| Method | Path | Auth | File:Line | Purpose |
| --- | --- | --- | --- | --- |
| POST | /auth/register | No | routes/auth.py:46 | Create user, return JWT + profile |
| POST | /auth/login | No | routes/auth.py:76 | Verify credentials, return JWT + profile |
| GET | /auth/me | Yes | routes/auth.py:89 | Return current user profile |
| POST | /upload-report | Yes | routes/upload.py:38 | OCR + NLP a lab report, persist Report, index for RAG |
| GET | /reports | Yes | routes/history.py:16 | List up to 200 of the caller's reports, newest first |
| POST | /patients | Yes | routes/patients.py:24 | Create a Patient record |
| GET | /patients/{patient_id}/reports | Yes | routes/patients.py:37 | List up to 50 reports for a patient (unguarded UUID parse) |
| POST | /chat | Yes | routes/chat.py:32 | Non-streaming RAG chat reply |
| POST | /chat/stream | Yes | routes/chat.py:43 | SSE-streamed RAG chat reply |
| GET | /radiology/status | No | radiology/routes.py:25 | CNN model load status/metadata |
| POST | /radiology/upload | Yes | radiology/routes.py:30 | Run chest X-ray inference, persist RadiologyStudy |
| GET | /radiology/studies | Yes | radiology/routes.py:92 | List up to 100 of the caller's studies |
| GET | /radiology/studies/{study_id} | Yes | radiology/routes.py:122 | Get one study (404 if not owned) |
| GET | /radiology/studies/{study_id}/heatmap | Yes | radiology/routes.py:146 | Stream the Grad-CAM PNG for a study |
| GET | /health | No | main.py:55 | Liveness + feature flags + radiology model status |

The frontend's own API client (src/lib/api.ts) matches every one of these routes one-to-one except chatOnce()/POST /chat, whose export exists but has no call site in the component tree (only the streaming variant is used by ChatPanel) -- effectively dead client code, though the backend route it targets is real and functional.


## 8. Authentication & Authorization


### 8.1 Flow

```mermaid
sequenceDiagram
    participant B as Browser (AuthProvider)
    participant A as POST /auth/login
    participant DB as Postgres users
    participant P as Protected route
    B->>A: {email, password}
    A->>DB: SELECT user WHERE email
    DB-->>A: hashed_password
    A->>A: bcrypt.checkpw()
    A->>A: create_access_token(sub=user.id), HS256, exp=+7d
    A-->>B: {access_token, token_type, user}
    B->>B: localStorage.setItem(\"medical_ai_token\", token)
    B->>P: Authorization: Bearer <token>
    P->>P: decode_access_token() -> sub -> get_current_user()
    P->>DB: SELECT user WHERE id=sub AND is_active
    DB-->>P: User row (or 401)
    P-->>B: 200 + resource (row-level filtered by user_id)
```


### 8.2 Mechanics

- Scheme: stateless JWT bearer tokens, HS256, signed in app/core/security.py. No refresh tokens, no server-side revocation/blacklist -- a stolen token remains valid for its full lifetime (default 7 days, ACCESS_TOKEN_EXPIRE_MINUTES=10080) with no way to invalidate a single session short of rotating the secret for everyone.
- Password hashing: bcrypt.hashpw/checkpw directly (not via passlib), in app/core/security.py:14-19.
- Guard dependency: app/core/deps.py:get_current_user -- 401 for missing/expired/invalid token or inactive user. A parallel get_optional_user exists but has no current callers (dead/reserved code).
- Frontend storage: localStorage key medical_ai_token (src/lib/auth.ts) -- readable by any script on the page, i.e. XSS-exposed; not an httpOnly cookie. Logout is a pure client-side wipe with no server-side call.
- Frontend gating: the new RouteGuard component (src/components/shell/route-guard.tsx) blocks rendering of protected pages while unauthenticated, but its own code comment explicitly documents that it is UX-only -- "backend routes are the real security boundary."


### 8.3 Authorization model

There is no role-based access control: no role/is_admin/scopes field on User, no permission tiers, no distinction between a regular user and an admin/clinician anywhere in the code. Authorization is purely row-level ownership -- every list/get query in the reviewed routes correctly filters by user.id (history.py:24, patients.py:47, chat.py:81, radiology/routes.py:100,129,153), and chat.py additionally guards against IDOR by scoping report_id lookups to Report.user_id == user.id (chat.py:78-84) before using that report as chat context.

> **Note.** The real backend/.env on disk (confirmed present, values not read) sets only DATABASE_URL, FRONTEND_ORIGIN, UPLOAD_DIR, LOG_LEVEL -- it does NOT set JWT_SECRET_KEY. app/core/security.py:9 falls back to the hardcoded string "change-me-in-production-medical-ai-secret" whenever that variable is unset. This means, as configured today, JWTs for this deployment are signed with a secret anyone can read directly from source control.


## 9. Routing Map

| Path | File | Protected? | Notes |
| --- | --- | --- | --- |
| / | src/app/page.tsx | N/A | Server component, immediate redirect("/dashboard") |
| /login | src/app/(os)/login/page.tsx | Public | Self-redirects to /dashboard if already authed |
| /register | src/app/(os)/register/page.tsx | Public | Same self-redirect pattern |
| /dashboard | src/app/(os)/dashboard/page.tsx | Protected | Health score, telemetry, AIStatusPill (see Sec. 22) |
| /reports | src/app/(os)/reports/page.tsx | Protected | Upload zone + report history + AI results |
| /assistant | src/app/(os)/assistant/page.tsx | Protected | RAG chat (ChatPanel) |
| /radiology | src/app/(os)/radiology/page.tsx | Protected | X-ray upload + study history + heatmap viewer |

All (os)-group pages share one layout chain: RootLayout -> (os)/layout.tsx -> AppShell -> RouteGuard. "Protected" above means RouteGuard withholds rendering until AuthProvider resolves a user; it is a client-side gate only (see Section 8.2). Two static nav components disagree on how they react to auth state: Navbar swaps its top-right control between "Sign in" and a user badge/logout button depending on auth state, while Sidebar's desktop nav rail and Navbar's own MOBILE_LINKS array always show a permanent "/login" ("Access") entry regardless of whether the user is already signed in.


## 10. State Management

No external state library (no Redux/Zustand/Jotai/React Query) is used anywhere; all shared state is React Context + hooks.

| Domain | Owner | Mechanism | Notes |
| --- | --- | --- | --- |
| Auth | src/providers/auth-provider.tsx | Context: {user, loading, login, logout, refreshUser} | Token in localStorage; hydrates via GET /auth/me on mount |
| Lab reports | src/providers/reports-provider.tsx + src/hooks/useReports.ts | Context wrapping a self-contained hook | Polls GET /reports every 12s (default); optimistic upsertReport() after upload |
| Radiology studies | Local to src/app/(os)/radiology/page.tsx | useState/useEffect/useCallback, page-scoped | No shared provider -- asymmetric with lab-report state, which is global |
| Chat history | Local to ChatPanel | useState<ChatMsg[]> | Not persisted; lost on navigation away from /assistant |

The most consequential state-management pattern is the SSE token stream for chat: src/lib/api.ts:chatStream() manually parses a ReadableStream/TextDecoder byte stream into data: {...} lines and dispatches onToken/onDone/onError callbacks -- this is the only place in the frontend doing raw stream parsing, and it is bespoke rather than using the browser's EventSource API (necessary here because EventSource cannot send a POST body or an Authorization header).


## 11. Components Overview


### 11.1 By feature area

| Area | Key components | Responsibility |
| --- | --- | --- |
| Shell/layout | app-shell, route-guard, page-header, ambient-background | Composition root, auth gate, page chrome, decorative background |
| Navigation | navbar, sidebar | Top bar (mobile+auth-aware) and desktop nav rail (static) |
| AI chat | chat-panel, chat-message | SSE chat UI over the RAG assistant |
| AI results (lab) | ai-insights, summary-panel, diagnosis-card, emergency-alerts, organ-risk-panel, reasoning-chain, severity-badge, confidence-meter | Composable display of one AIResult payload |
| Radiology | radiology-upload-zone, radiology-history, radiology-report-view | X-ray upload, past-study list, structured report + probability chart |
| Charts | health-score, risk-chart | Dashboard summary widgets |
| History | report-card, report-history | Lab-report list with a client-computed severity heuristic |
| Upload | upload-zone, upload-button | Drag/drop lab-report upload (near-duplicate of radiology-upload-zone) |
| Analysis | analysis-theater | Simulated multi-stage upload progress animation (timer-driven, not real telemetry) |
| UI kit | button, card, loader, telemetry-card, ai-status-pill | Generic presentational primitives |


### 11.2 Cross-cutting observations

- upload/upload-zone.tsx and radiology/radiology-upload-zone.tsx share the same prop shape and internal drag-state logic and could be unified into one component parameterized by accept-type/copy/icon.
- diagnosis-card.tsx parses a free-text reference_range string (e.g. "3.5-5.0", "<200") with bespoke regex to position a progress bar -- fragile against unexpected formats (units embedded, non-ASCII dashes, negative ranges).
- Two independent severity classifiers exist: the backend-computed summary.overall_risk (used by SummaryPanel/HealthScore) and a client-only worstSeverity() count-threshold heuristic in report-card.tsx -- these can disagree for the same report.


## 12. Services Overview


### 12.1 Backend services

| Service | File | Purpose |
| --- | --- | --- |
| Lab NLP engine | app/nlp/engine.py | Orchestrates OCR-correction, marker matching, severity, reasoning into one result dict |
| OCR pipeline | app/ocr/ocr_pipeline.py + pdf/image extractors | Hybrid digital-text/Tesseract extraction |
| RAG service | app/ai/rag.py + vector_store.py + embeddings.py | Context assembly + streamed LLM response (OpenAI or local fallback) |
| Radiology service | app/radiology/service.py | Bridges the API to the offline backend/ai/predict.py CNN inference module |
| Auth/security | app/core/security.py, app/core/deps.py | Token issuance/verification, password hashing, DI guards |


### 12.2 Frontend API client

src/lib/api.ts, auth.ts, and radiology-api.ts together form the entire HTTP client layer -- no generated client, no OpenAPI codegen, all fetch calls hand-written. Common conventions: an ApiError(message, status) class thrown on non-OK responses, a parseJsonSafe() helper that tolerates empty/malformed bodies, and authHeaders() attaching Authorization: Bearer <token> from localStorage. auth.ts imports from api.ts and api.ts imports authHeaders from auth.ts -- a circular module dependency that works today (no top-level side effects depend on evaluation order) but is fragile.

fetchRadiologyHeatmapObjectUrl() (radiology-api.ts) is the one non-trivial client routine: since the heatmap endpoint requires an Authorization header that a plain <img src> cannot send, it fetches the PNG as a blob and creates an object URL, with correct URL.revokeObjectURL cleanup on unmount/id-change in the calling page.


## 13. Data Flow


### 13.1 Lab report upload

```mermaid
sequenceDiagram
    participant U as User (Reports page)
    participant API as POST /upload-report
    participant OCR as app/ocr
    participant NLP as app/nlp/engine
    participant DB as Postgres
    participant RAG as app/ai/vector_store
    participant Disk as data/uploads

    U->>API: multipart file (pdf/png/jpg/...)
    API->>API: validate extension + non-empty
    API->>OCR: extract_document_text()
    OCR-->>API: extracted_text (+ ocr metadata)
    API->>NLP: interpret_labs(filename, text)
    NLP-->>API: {summary, findings, organ_systems, categories}
    API->>DB: INSERT reports (user_id, text, ai_result)
    API->>RAG: index_report() -> chunk + embed -> document_chunks
    API->>Disk: write original file (best-effort, failure only logged)
    API-->>U: UploadResponse (id + full AIResult)
    U->>U: reports-provider.upsertReport() (optimistic UI update)
```

Two ordering details are deliberate, per code comments in app/routes/upload.py: the raw file write happens after the DB commit and RAG indexing, and UPLOAD_DIR defaults to a path outside backend/app specifically so that uvicorn --reload (which watches backend/app) does not restart mid-request. A consequence is that file-write failures are silent (logged only) -- the DB row and AI result exist even if the raw file never reaches disk.


### 13.2 Chest X-ray upload

```mermaid
sequenceDiagram
    participant U as User (Radiology page)
    participant API as POST /radiology/upload
    participant SVC as app/radiology/service
    participant CNN as backend/ai/predict.analyze_chest_xray
    participant Disk as data/radiology/{study_id}/
    participant DB as Postgres radiology_studies

    U->>API: multipart image
    API->>API: validate extension
    API->>SVC: process_chest_xray_upload()
    SVC->>Disk: write original image
    SVC->>CNN: analyze_chest_xray(path, heatmap_output)
    CNN->>CNN: forward pass -> softmax -> Grad-CAM -> QC metrics
    CNN-->>SVC: diagnosis, confidence, report, analysis
    SVC->>Disk: write heatmap.png
    SVC-->>API: merged result + paths
    API->>DB: INSERT radiology_studies
    API-->>U: diagnosis + confidence + heatmap URL
```


### 13.3 RAG chat

POST /chat or /chat/stream -> optional ownership-scoped Report lookup -> build_clinical_context() (report's own ai_result summary + top 4 semantically-scored chunks from document_chunks) -> generate_response_stream() -> either an OpenAI chat-completions SSE proxy (if OPENAI_API_KEY is set) or a fully offline, keyword-templated local assistant -> tokens streamed to the browser and rendered incrementally in ChatPanel.


## 14. Business Logic Summary


### 14.1 Lab-report interpretation (entirely rule-based, no ML classifier)

app/nlp/engine.py:interpret_labs() runs a deterministic pipeline: OCR-error correction (ocr_correction_engine.py) -> German-report normalization (german_lab_parser.py, german_aliases.py) -> per-line marker resolution via a three-tier matcher (fuzzy_matcher.py: alias-prefix -> exact alias -> difflib fuzzy ratio over ~90 canonical markers and 500+ aliases in marker_aliases.py) -> reference-range lookup against an ~85-marker table (medical_ranges.py) -> unit normalization/conversion (unit_normalizer.py) -> severity classification by relative deviation percentage (severity_engine.py) -> condition/pattern detection (disease_detector.py, explicitly documented in its own docstring as "intentionally heuristic... can be replaced by an ML classifier later") -> multi-marker reasoning narrative and organ-system scoring (clinical_reasoning.py) -> templated recommendations (recommendation_engine.py). An optional transformer NER model (d4data/biomedical-ner-all, gated off by default via ENABLE_ML_NER) only ever boosts confidence of findings already found by the regex pipeline -- it never independently discovers a finding.


### 14.2 Chest X-ray triage (transfer-learned CNN)

Three interchangeable ImageNet-pretrained backbones (ResNet50, DenseNet121, EfficientNet-B0) are trained and compared; the current production checkpoint is ResNet50 at 94.72% test accuracy / 95.37% macro-F1 (per docs/RADIOLOGY_3CLASS_IMPLEMENTATION_REPORT.md), classifying NORMAL / PNEUMONIA / TUBERCULOSIS. Inference additionally produces Grad-CAM explainability heatmaps, an affected-side estimate (left/right/bilateral, by comparing heatmap mass), and a classical computer-vision image-quality score (blur via Laplacian variance, brightness/exposure/contrast, a homemade noise estimator, resolution/orientation checks). Class imbalance is handled via inverse-frequency-weighted cross-entropy loss rather than oversampling, to avoid overfitting the minority TB class.


### 14.3 Dataset governance

Source datasets (chest_xray, tuberculosis, shenzhen_tb) are never modified in place; each merged training corpus is a versioned snapshot under datasetMR/versions/{id}/ with a manifest.json and merge_report.json. Two dedup strategies exist across the tooling: exact MD5 hash (unified_dataset.py, the earlier approach) and perceptual hash / pHash (dataset_versioning.py, the current approach, which also catches near-duplicate resized/recompressed images across sources). A Shenzhen-dataset retraining experiment (v2) was evaluated and explicitly NOT promoted to production because it regressed TB-class F1 on the harder test split -- documented candidly in docs/RADIOLOGY_SHENZHEN_MERGE_REPORT.md as a deliberate engineering decision, not a failure.


## 15. Environment Variables Used

Variable names only; no values were read from any real .env file during this audit.


### 15.1 backend/.env.example (documented)

| Variable | Purpose |
| --- | --- |
| DATABASE_URL | Postgres connection string |
| JWT_SECRET_KEY | HS256 signing secret -- has an unsafe hardcoded fallback if unset |
| FRONTEND_ORIGIN | CORS allow-origin |
| UPLOAD_DIR | Lab-report file storage root |
| LOG_LEVEL | Python logging level |
| TESSERACT_LANG | OCR language pack, default eng+deu |
| OCR_MIN_CHARS_PER_PAGE | Threshold to decide digital-text vs. OCR per PDF page |
| EMBEDDING_MODEL | sentence-transformers model name for RAG embeddings |


### 15.2 Additional variables referenced in code (not in .env.example)

| Variable | Referenced in |
| --- | --- |
| ACCESS_TOKEN_EXPIRE_MINUTES | app/core/security.py |
| OCR_DPI_SCALE | app/ocr/ocr_pipeline.py |
| EMBEDDING_BACKEND | app/ai/embeddings.py (set to "hash" forces the non-semantic fallback) |
| OPENAI_API_KEY, OPENAI_MODEL | app/ai/rag.py -- enables the OpenAI-backed chat path |
| ENABLE_ML_NER, NER_MODEL | app/ai/ner_extractor.py |
| RADIOLOGY_UPLOAD_DIR, RADIOLOGY_DATASET_ROOT, RADIOLOGY_TRAIN_DATA, RADIOLOGY_MODEL_DIR | backend/ai/config.py |
| RADIOLOGY_IMAGE_SIZE, RADIOLOGY_BATCH_SIZE, RADIOLOGY_EPOCHS, RADIOLOGY_LR, RADIOLOGY_EARLY_STOP, RADIOLOGY_NUM_WORKERS | backend/ai/config.py (training hyperparameters) |
| RADIOLOGY_CONFIDENCE_THRESHOLD, TB_TRAIN_RATIO, TB_VAL_RATIO | backend/ai/config.py |


### 15.3 frontend/.env.local.example

| Variable | Purpose |
| --- | --- |
| NEXT_PUBLIC_API_URL | Backend base URL, default http://localhost:8000 -- inlined into the client bundle at build time |

> **Note.** The real backend/.env on disk sets only DATABASE_URL, FRONTEND_ORIGIN, UPLOAD_DIR, LOG_LEVEL -- notably omitting JWT_SECRET_KEY (see Section 8.3) and OPENAI_API_KEY (meaning the chat assistant currently runs in its offline templated fallback mode, not against a real LLM).


## 16. Third-Party Services

| Service | Role | Integration point | Required? |
| --- | --- | --- | --- |
| OpenAI Chat Completions API | Optional LLM backend for the clinical chat assistant | app/ai/rag.py, raw httpx SSE POST, model default gpt-4o-mini | Optional -- falls back to an offline templated assistant if OPENAI_API_KEY is unset |
| Tesseract OCR (local binary) | OCR engine for scanned PDF pages and images | app/ocr/ocr_pipeline.py, app/ocr/image_extractor.py via pytesseract | Required for scanned documents; degrades gracefully (empty text) if not installed |
| Hugging Face model hub (implicit) | Source of the biomedical-ner-all NER model and sentence-transformers embedding model | app/ai/ner_extractor.py, app/ai/embeddings.py | Optional (NER gated off by default); embeddings fall back to a non-semantic hash if unavailable |

No payment provider, no email/SMS provider, no analytics/telemetry SDK, no error-tracking service (e.g. Sentry), and no CDN/object-storage integration were found anywhere in the codebase -- all file storage is local disk.


## 17. Dependencies Overview


### 17.1 Backend (requirements.txt, requirements-lite.txt, requirements-radiology.txt)

| Group | Packages |
| --- | --- |
| Web framework | fastapi>=0.115.0, uvicorn[standard]>=0.30.0, python-multipart>=0.0.9, pydantic>=2.7.0 |
| Database | SQLAlchemy>=2.0.30, psycopg2-binary>=2.9.9 |
| Auth/security | bcrypt>=4.1.0, python-jose[cryptography]>=3.3.0 |
| OCR | pytesseract>=0.3.10, Pillow>=10.0.0, PyMuPDF>=1.24.0 |
| RAG/NLP-support (lite-excluded) | sentence-transformers>=2.7.0 |
| Radiology (additive, requirements-radiology.txt) | torch>=2.0.0, torchvision>=0.15.0, matplotlib>=3.8.0, imagehash>=4.3.0 |
| Utility | python-dotenv>=1.0.1, email-validator>=2.1.0, numpy>=1.26.0, httpx>=0.27.0 |

All backend pins are minimum-version only (>=), with no lockfile (no pip-compile / poetry.lock) -- builds are not fully reproducible; requirements-lite.txt is a comment-only "profile" (-r requirements.txt with prose explaining what it omits), not an enforced constraint set.


### 17.2 Frontend (package.json)

| Group | Packages |
| --- | --- |
| Core | next ^15.3.0, react 19.2.4, react-dom 19.2.4 |
| UI/animation | framer-motion ^12.40.0, lucide-react ^1.16.0 |
| Styling (dev) | tailwindcss ^4, @tailwindcss/postcss ^4 |
| Types/lint (dev) | typescript ^5, eslint ^9, eslint-config-next ^15.3.0, @types/node ^20, @types/react ^19, @types/react-dom ^19 |


## 18. Performance Notes

- RAG similarity search is a full per-report table scan with in-Python cosine similarity (app/ai/vector_store.py) -- fine at current chunk counts, but will not scale past a modest number of chunks per report without an ANN index (pgvector or similar).
- Reports list (GET /reports) and radiology studies list are both capped with a simple LIMIT (200 and 100 respectively) with no pagination/cursor support -- acceptable for a single-user coursework deployment, a real limitation at scale.
- The frontend polls GET /reports every 12 seconds (useReports default) rather than using push/websocket updates -- unnecessary request volume for what is otherwise an infrequently-changing list, though harmless at this scale.
- OCR/CNN inference are synchronous, in-request operations (no background job queue) -- a slow OCR pass or a CPU-only CNN forward pass blocks the HTTP worker for the duration of the request; there is no request timeout or async offload observed.
- backend/models/radiology/runs/ accumulates a full checkpoint per training run with no pruning (~398 MB across 10 runs at time of audit, growing unbounded) -- a storage management gap for the training workflow, not the live API.
- Radiology CNN inference is explicitly CPU-only in the API path per docs/RADIOLOGY_ARCHITECTURE.md (GPU/MPS is only used at training time) -- expected latency for a ResNet50 forward pass plus Grad-CAM plus classical CV QC analysis is not benchmarked anywhere in the repository.


## 19. Security Review

Findings are listed most to least significant. This section documents observations only -- no remediation was performed.


### 19.1 Authentication / secrets

- Hardcoded JWT secret fallback (app/core/security.py:9); the real backend/.env does not currently set JWT_SECRET_KEY, so this fallback is presently active (see Section 8.3).
- 7-day default token lifetime with no refresh/rotation/revocation mechanism.
- Password policy is weak: >=8 characters, at least one letter and one digit (app/routes/auth.py:49-53) -- no complexity beyond that, no common-password check, no login rate limiting/lockout anywhere in the codebase.
- docker-compose.yml commits a real (if trivial) Postgres credential pair (postgres/postgres) in plaintext to a tracked file -- acceptable only because it is explicitly local-dev-only and the port is not intended to be internet-exposed, but worth flagging as a habit to avoid in shared/tracked files.


### 19.2 Input handling / file uploads

- File-type validation is extension-allowlist only on both upload endpoints (app/routes/upload.py, app/radiology/routes.py) -- no magic-byte/content-type verification, no enforced request body size limit at the route level.
- Uploaded filenames are timestamp-prefixed but the base filename is not otherwise sanitized before being used to construct a storage path -- a potential path-traversal vector that was not deeply penetration-tested in this audit but is worth dedicated verification.
- GET /patients/{patient_id}/reports parses the path param with a bare uuid.UUID(...) and no try/except (app/routes/patients.py:43), unlike the equivalent guarded pattern in chat.py -- a malformed UUID yields an unhandled 500 rather than a clean 400 (a robustness gap, not itself an authorization bypass since the query is still user_id-scoped).


### 19.3 Data exposure / PHI

> **Note.** Significant finding: filenames in backend/uploads/ and data/uploads/ (e.g. "ALI MIRZAI.pdf", "Mostafa.pdf") strongly suggest real or real-looking patient documents have been uploaded to the local development environment, sitting unencrypted on disk. These directories are correctly excluded from git via the root .gitignore, so they were not pushed to any remote -- but local-disk exposure, with no encryption-at-rest and no directory-level access control, is a genuine PHI-handling risk independent of version control hygiene. File contents were not opened during this audit.

- CORS is restricted to a single configurable FRONTEND_ORIGIN (not a wildcard) by default, but is combined with allow_credentials=True and allow_methods/headers=["*"] -- safe as currently configured, but would become a real hole if FRONTEND_ORIGIN were ever misconfigured to a wildcard or an untrusted value.
- The chat SSE error path (app/routes/chat.py) catches broad Exception and emits the raw exception text as an {"error": ...} SSE event -- could leak internal error detail to the client in failure cases.
- SQL injection risk is low: all raw SQL (app/database/schema.py) is static DDL with no user-input interpolation; all request-facing queries go through the SQLAlchemy query builder with bound parameters.


### 19.4 Authorization

Row-level ownership checks are consistently applied across every reviewed list/get/detail endpoint. No RBAC exists, which is a reasonable simplification for a single-role coursework app but would need to be added before any multi-role (clinician/admin/patient) production use.


## 20. Technical Debt

1. No automated tests anywhere in the repository (confirmed: no test files outside vendored dependencies in .venv/node_modules) and no CI/CD configuration (no .github/workflows or any other pipeline definition) -- correctness currently relies entirely on manual verification.
2. No Alembic / versioned migrations -- schema changes are hand-written, idempotent SQL run on every app boot, with a documented bootstrap-ordering fragility (Section 6).
3. Confirmed metadata/checkpoint mismatch in the radiology model card: backend/models/radiology/metadata.json currently reports "architecture": "densenet121", but the checkpoint it actually describes (best.pt) is a ResNet50 (cross-verified by file size and by evaluation_report.json, which correctly says "resnet50"). Root cause: backend/ai/shenzhen_pipeline.py writes metadata.json unconditionally from the newest training run's winner, even when that candidate was explicitly rejected for production (production_replaced: false per docs/RADIOLOGY_SHENZHEN_MERGE_REPORT.md). Any caller trusting metadata.json (including get_model_info(), surfaced via GET /radiology/status) reports the wrong architecture and wrong test metrics for the model that is actually serving predictions.
4. Duplicated/superseded dataset-management code in backend/ai/: three separate modules (unified_dataset.py, dataset_versioning.py, dataset_manager.py) implement overlapping "merge sources into train/val/test" logic. dataset_manager.py predates the 3-class upgrade (its count_images()/validate_dataset() never account for TUBERCULOSIS) and is not imported by any current training/inference entry point -- a stale-code removal candidate.
5. backend/training/*.py (ClinicalBERT NER fine-tuning scaffold) is disconnected placeholder code -- train.py's main() literally prints "Training scaffold ready... " and performs no training; the actually-used NER model (app/ai/ner_extractor.py) is a different, already-pretrained Hugging Face model unrelated to this scaffold.
6. The RAG "vector store" is a linear-scan JSONB column, not an indexed vector database, and its embedding step silently degrades to a non-semantic hash function when sentence-transformers is unavailable, with only a one-time log line as a signal (Section 12.1, 19.3).
7. backend/uploads/ is a stale, code-unreferenced legacy upload directory (storage moved to data/uploads/ at the repository root) containing old files that nothing in the current codebase reads or writes.
8. An empty, aborted training-run directory (backend/models/radiology/runs/resnet50_20260531_202007/) was left on disk with no checkpoint or history file -- evidence training-run cleanup is not automated.
9. datasetMR/chest_xray/ contains a duplicated nested chest_xray/chest_xray/ copy and a stray __MACOSX/ archive-metadata folder (leftover from an unzip) -- unnecessary bloat in an already multi-gigabyte dataset directory.
10. Frontend: two independent severity-classification implementations (backend summary.overall_risk vs. client-side worstSeverity() heuristic) can disagree for the same report; two near-duplicate upload-zone components; a circular module import between src/lib/api.ts and src/lib/auth.ts; chatOnce() is exported but unused.
11. frontend/README.md was never updated from the create-next-app boilerplate, unlike the project's root README.md, which was deliberately rewritten.


## 21. Potential Risks

| Risk | Impact | Likelihood / trigger |
| --- | --- | --- |
| JWT secret fallback active in current config | Token forgery, full account takeover | Active today -- JWT_SECRET_KEY is unset in backend/.env |
| Real patient-named files on local disk, unencrypted | PHI exposure if the dev machine/disk is compromised or shared | Already present -- files exist now |
| No automated tests / no CI | Regressions ship silently, especially across the OCR/NLP/RAG pipeline's many small modules | Ongoing, every future change |
| Metadata.json / checkpoint mismatch | Wrong model provenance reported to any consumer of GET /radiology/status or the model card | Active today |
| RAG embedding silent hash-fallback | Chat retrieval quality silently degrades to near-random with no user-facing warning | Whenever sentence-transformers/model download is unavailable (e.g. requirements-lite installs) |
| No file-content validation on uploads | Malformed/malicious files processed as PDFs/images; possible path-traversal via unsanitized filenames | Any user-supplied upload |
| No rate limiting on auth endpoints | Credential brute-forcing | Any internet-exposed deployment |
| No pagination on list endpoints | Response size / latency grows unbounded with report count | As a single user's report volume grows past ~200 |
| UI simulates state not backed by reality (fake progress bar, fake status pill, fabricated health score) | User trust/misinterpretation risk in a clinical-facing tool | Present in current UI on every visit |
| Squashed single-commit git history | No commit-level audit trail of how sensitive logic (auth, data handling) evolved | Already the case |


## 22. Unused Files / Dead Code

| Item | Location | Evidence |
| --- | --- | --- |
| Legacy upload directory | backend/uploads/ | Zero references found anywhere in current app code; storage moved to data/uploads/ |
| dataset_manager.py | backend/ai/dataset_manager.py | Not imported by train.py, shenzhen_pipeline.py, or predict.py; predates the 3-class taxonomy |
| ClinicalBERT training scaffold | backend/training/*.py | main() prints a placeholder message and performs no actual training; unrelated to the NER model actually used at runtime |
| get_optional_user() | backend/app/core/deps.py | Defined but no current route imports/uses it |
| chatOnce() | frontend/src/lib/api.ts | Exported but no component calls it; only chatStream() is used |
| AIResult.categories / CategorySummary type | frontend/src/types/medical.ts | Populated by lib/medical-utils.ts but not rendered by any component found |
| create-next-app boilerplate SVGs | frontend/public/{file,globe,next,vercel,window}.svg | grep across src/ found zero references |
| Empty aborted training run | backend/models/radiology/runs/resnet50_20260531_202007/ | Directory exists with no checkpoint/history file inside |
| Duplicated dataset copy + archive artifact | datasetMR/chest_xray/chest_xray/, datasetMR/chest_xray/__MACOSX/ | Nested duplicate directory and unzip metadata folder |


## 23. Overall Project Strengths

- The request-time OCR/NLP pipeline is genuinely well-factored: every module in app/ocr/ and app/nlp/ is small (largest is 231 lines, a data table, not logic), single-purpose, and consumed exactly where expected -- no god files, no dead code found in this part of the system.
- Consistent, correct row-level authorization: every list/detail endpoint reviewed filters by the authenticated user's id, including a deliberate IDOR guard on chat's report_id lookup.
- The project is unusually candid about its own ML limitations: docs/RADIOLOGY_SHENZHEN_MERGE_REPORT.md documents a retrained model that regressed and was explicitly not shipped, and proposal/Project_Proposal.md contains a genuinely thorough Ethics Statement (automation bias, false-negative/positive risk, population/geographic bias, dataset-shortcut risk, explicit scope limitations).
- Deliberate architectural separation between the two AI subsystems (lab/NLP vs. radiology/CNN), documented up front in docs/RADIOLOGY_ARCHITECTURE.md and honored in the actual code -- the radiology module was added without touching the existing /upload-report contract.
- Sound data-hygiene practices in the ML tooling: perceptual-hash near-duplicate detection across merged datasets, versioned dataset snapshots with manifests, and a conditional (not automatic) production-checkpoint promotion policy based on measured test performance.
- .gitignore is well-targeted and correctly excludes all large/sensitive runtime directories (data/, datasetMR/, backend/uploads/, .env, model binaries) while still tracking the small evaluation artifacts (metadata.json, confusion_matrix.png) needed for review.
- Frontend error handling is consistently typed (a single ApiError class) with a specific, user-friendly "can't reach the API" message pattern used at the two most important entry points (report upload, radiology upload).


## 24. Areas That May Need Attention (documentation only)

These are observations for the project owner to consider; per this engagement's scope, none of them were acted on.

- Set JWT_SECRET_KEY in the real environment and consider failing startup loudly if it is absent, rather than silently falling back to a source-controlled value.
- Decide on a real migration strategy (Alembic or an equivalent) before the schema changes further -- the current auto-run-on-boot raw-SQL approach has a demonstrated bootstrap-ordering fragility.
- Fix the shenzhen_pipeline.py metadata-write bug so metadata.json only reflects the checkpoint actually being served, never a rejected candidate.
- Reconcile the UI elements that currently simulate state (AnalysisTheater's fake progress stages, the dashboard's hardcoded AIStatusPill, HealthScore's fabricated-72 fallback) with real backend signals, or clearly label them as illustrative.
- Establish a policy for handling apparently real patient files that have already landed in local upload directories, and consider whether local-disk encryption or an access-controlled storage backend is warranted before any shared/deployed use.
- Add at least a minimal automated test suite and a CI pipeline before further feature work, given the current absence of both.
- Clarify whether the RAG chat's silent hash-embedding fallback should instead hard-fail or surface a visible degraded-mode indicator to end users.
- Reconcile the two independent severity-classification implementations (backend vs. report-card.tsx) so they cannot disagree for the same report.
- Consider whether dataset_manager.py and backend/training/ should be removed or explicitly marked archival, and whether backend/models/radiology/runs/ needs a retention/pruning policy.


## 25. Final Architecture Summary

This is a two-pipeline clinical-AI coursework platform with a conventional, thin three-tier shape: a Next.js 15 / React 19 SPA, a single FastAPI process owning all business logic and ML orchestration, and a single Postgres database. Its strongest engineering is in the deterministic, well-staged lab-report OCR/NLP pipeline and in the disciplined, well-documented radiology ML workflow (versioned datasets, conditional model promotion, explainability, and classical-CV quality checks alongside the CNN). Its weakest points are the ones typical of a project that has not yet crossed into production hardening: no tests or CI, hand-rolled schema migration, an unset production secret currently falling back to a hardcoded value, a not-quite-real vector store, and a handful of UI elements that simulate state rather than reflect it. The working tree at the time of this audit shows the project actively closing one of those gaps -- tightening authentication on the previously-open radiology endpoints -- which is consistent with a codebase that is aware of its own maturity level and is incrementally addressing it.

For a reader who wants the single most load-bearing fact about this system: every piece of medical "intelligence" in the platform -- lab interpretation, condition detection, severity, and recommendations -- is deterministic rule/threshold logic over a curated reference-range and alias table, not a trained model; the one place a trained model is actually making a clinical call is the chest X-ray classifier, and that model's own governance artifacts (metadata.json) currently misdescribe which architecture is live. Any reviewer evaluating this platform's clinical claims should start from those two facts.
