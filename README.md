## NL2SQL Clinic Assistant (Vanna 2.0 + FastAPI + Gemini)

This project builds a full Natural Language to SQL pipeline:

`Terminal question -> FastAPI /chat -> Vanna 2.0 (Gemini) SQL generation -> SQLite query -> terminal answer`

It includes:
- `setup_database.py`: creates `clinic.db` and seeds realistic clinic data
- `vanna_setup.py`: configures Vanna 2.0 Agent + Gemini + SQLite tools
- `seed_memory.py`: creates persistent seed examples file used to hydrate DemoAgentMemory at API runtime
- `main.py`: FastAPI app with `/health` and `/chat`
- `run_local.py`: single runnable terminal script that starts API locally and prints answers

## 1) Use the required venv (`nl2sql/venv`)

From `C:\Users\VEDANT\Desktop\nl2sql`:

```powershell
.\venv\Scripts\Activate.ps1
python --version
```

## 2) Install dependencies

```powershell
pip install -r requirements.txt
```

## 3) Configure environment

Copy `.env.example` to `.env` and fill your Gemini key:

```powershell
Copy-Item .env.example .env
```

Set at least:
- `GOOGLE_API_KEY=...`
- optional: `GEMINI_MODEL=gemini-2.5-flash`

## 4) Create database

```powershell
python setup_database.py
```

This generates `clinic.db` with:
- 200 patients
- 15 doctors
- 500 appointments
- 350 treatments
- 300 invoices

## 5) Seed Vanna memory

```powershell
python seed_memory.py
```

This writes `memory_seed_data.json`. The API loads these examples into `DemoAgentMemory` when `/chat` is first called.

## 6) Run API directly (optional)

```powershell
uvicorn main:app --host 127.0.0.1 --port 8000
```

Endpoints:
- `GET /health`
- `POST /chat` with JSON body:

```json
{
  "question": "Show me top 5 patients by spending"
}
```

## 7) Single runnable terminal flow (recommended)

This script starts FastAPI locally, calls `/chat`, and prints answers in terminal.

One question:

```powershell
python run_local.py --question "How many patients do we have?"
```

Interactive mode:

```powershell
python run_local.py
```

If already seeded and you want faster startup:

```powershell
python run_local.py --skip-seed
```

## SQL safety and error handling

`main.py` enforces:
- SELECT/CTE-only SQL
- blocks dangerous keywords (`INSERT`, `UPDATE`, `DELETE`, `DROP`, `EXEC`, etc.)
- blocks SQLite system tables (`sqlite_master`, `sqlite_schema`, etc.)
- friendly errors for SQL generation failures, DB errors, and no-result cases

## Architecture

1. Terminal/user sends a natural-language question.
2. FastAPI `/chat` calls Vanna setup and Gemini-backed generation.
3. Generated SQL is validated for safety.
4. SQLite query is executed on `clinic.db`.
5. Response returns SQL, columns, rows, row count, and optional chart payload.
