# Professional Project Structure (React + FastAPI)

This repository now follows a feature-and-layer based structure suitable for hackathons and production growth.

## Root

```text
pet-care/
├─ backend/                 # FastAPI service
├─ frontend/                # React app
├─ tests/                   # Cross-stack/integration tests
├─ memory/                  # Non-runtime notes/state
├─ tmp/                     # Temporary artifacts
├─ test_reports/            # Generated reports
├─ README.md
└─ PROJECT_STRUCTURE.md
```

## Backend (FastAPI)

```text
backend/
├─ app/
│  ├─ api/
│  │  └─ v1/
│  │     └─ endpoints/      # Route modules by domain (pets, adoption, payments, ai, etc.)
│  ├─ core/                 # Settings, env loading, security, constants
│  ├─ db/                   # Database connection/session/repositories
│  ├─ models/               # DB models/entities
│  ├─ schemas/              # Pydantic request/response DTOs
│  ├─ services/
│  │  └─ ai/                # AI integration/business services
│  └─ utils/                # Shared backend helpers
├─ scripts/
│  ├─ data_import/          # One-off/recurring dataset import scripts
│  └─ db_sync/              # Database sync/maintenance scripts
├─ data/
│  └─ raw/
│     └─ imagenetdogs/      # Raw dataset/index source files only
├─ tests/
├─ server.py                # Current app entrypoint (can later delegate to app/main.py)
└─ requirements.txt
```

## Frontend (React)

```text
frontend/src/
├─ app/
│  ├─ routes/               # Central route config/composition
│  └─ providers/            # App-level providers (auth/query/theme)
├─ pages/                   # Page-level containers
│  ├─ Landing/
│  ├─ Auth/
│  └─ Dashboards/
├─ features/                # Business feature modules
│  └─ adoption/
│     └─ components/
├─ components/
│  ├─ ui/                   # Reusable design-system primitives
│  ├─ layout/               # Headers/nav/shell/layout blocks
│  └─ icons/                # Reusable icon components/assets
├─ context/                 # React contexts
├─ hooks/                   # Reusable custom hooks
├─ lib/
│  ├─ api/                  # API client helpers
│  ├─ dogApi.js             # Dog API integration client
│  ├─ payments.js           # Payment flow helpers
│  └─ chatRoom.js
├─ App.js
└─ index.js
```

## Where Things Should Live

- Database connection logic: `backend/app/db/`
- AI tool processing scripts/services: `backend/app/services/ai/` and batch jobs in `backend/scripts/data_import/`
- Reusable UI icons and buttons: `frontend/src/components/icons/` and `frontend/src/components/ui/`
- Main page layouts and route-level screens: `frontend/src/pages/` (shared shells in `frontend/src/components/layout/`)
