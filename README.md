SKU Mapping — Bidding Estimation
================================

High-level summary
------------------
This repository contains tools for mapping project takeoff items (descriptions) to SKU records in a product database and producing bidding/estimation support. It includes:

- A backend API (FastAPI-style) that exposes SKU-matching services and utilities under `backend/`.
- A frontend UI (React + Vite) under `frontend/` for interactive SKU mapping and review.
- Utility scripts (top-level `main.py`) used for ad-hoc processing of Excel takeoff files and producing matched outputs.
- Automation helpers: `Makefile`, `deploy.sh`, and `mapper.service` for deployment.

Highlights
----------
- Normalizes and parses product descriptions (dimensions, R-values, grade, thickness).
- Uses a hybrid scoring approach combining fuzzy text matching and domain-specific heuristics to find best SKU matches.
- Supports Azure OpenAI integration for LLM-powered features (configurable via environment variables).

Quick start — development
-------------------------
Prerequisites:

- Node.js + npm (for frontend)
- Python 3.9+ and a virtual environment tool
- `pip` to install Python dependencies

Run frontend (development):

```bash
cd frontend
npm install
npm run dev
```

Open the frontend at:

```
http://localhost:5173/
```

Run backend (development):

```bash
cd backend
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

Open the API docs at:

```
http://127.0.0.1:8000/docs
```

Ad-hoc SKU mapping script
--------------------------
There is a top-level `main.py` that demonstrates the SKU mapping workflow against Excel files in `docs/`. It is intended as an example/utility rather than the production API entrypoint. To run it locally (make sure required Excel files exist):

```bash
python main.py
```

Configuration and secrets
-------------------------
The backend reads configuration from environment variables (see `backend/app/config.py`). Important variables include:

- `AZURE_OPENAI_ENDPOINT`
- `AZURE_OPENAI_API_KEY`
- `AZURE_OPENAI_DEPLOYMENT`

Use a `.env` file for development (the app uses pydantic-settings and will load `.env`). Do NOT commit `.env` to version control. Provide a `.env.example` with placeholder values for collaborators.

Project layout
--------------
Top-level

- `main.py` — utility script demonstrating Excel-based takeoff processing and SKU mapping logic
- `Makefile`, `deploy.sh`, `mapper.service` — deployment and packaging helpers
- `requirements.txt` — shared Python dependencies for quick scripts

Frontend

- `frontend/` — React + Vite application. Key files:
  - `package.json` — frontend dependencies and scripts
  - `src/` — React source code

Backend

- `backend/` — Python backend
  - `main.py` — uvicorn entrypoint that creates the ASGI app
  - `app/` — application package
    - `api/` — API routes and schema definitions
    - `models/` — data models used by services
    - `services/` — core SKU-matching services and utilities
    - `config.py` — configuration using environment variables
    - `logging_config.py` — logging setup
  - `requirements.txt` / `pyproject.toml` — backend dependencies

Tests & demos
-------------
- `test/` and `test.py` contain small examples and tests—run them with your preferred test runner or by executing `python test.py`.

How the SKU matching works (high level)
--------------------------------------
1. Normalize description text: convert units, expand abbreviations, convert fractions and dimensions to standard formats.
2. Parse structured attributes (dimensions, length, grade, R-value, insulation type).
3. Generate fuzzy matches (via RapidFuzz) to select top candidate SKUs.
4. Apply domain-specific scoring (`hybrid_score`) that weights fuzzy similarity plus attribute matches (dimensions, R-values, keywords).
5. Return top N matches along with confidence scores for review.

Deployment
----------
The `Makefile` includes targets to build the frontend, package the backend, sync to a remote server, and run a remote deploy script. Typical workflow:

```bash
# build frontend
make build-frontend
# package backend and frontend into dist/
make package
# sync and deploy to configured server
make sync
make deploy-remote
```

Security & pre-publish checklist
--------------------------------
- Add a `.env.example` (placeholders only) and ensure `.env` is in `.gitignore`.
- Remove or relocate any files containing personal or sensitive data (Excel files under `docs/`, local DBs).
- If any secrets were accidentally committed, rotate them and scrub history (BFG or git-filter-repo).

Contributing
------------
If you want to extend the matching logic or add new data sources:

- Add parsing rules to `main.py` or move them into `backend/app/services/` as reusable functions
- Add new API endpoints under `backend/app/api/`
- Update frontend components under `frontend/src/` to call the new APIs

Contact / next steps
--------------------
If you want, I can:

- Add a `.env.example` and update `.gitignore` to exclude common secret filenames
- Run a search for likely secrets in this repository and produce a short remediation plan

