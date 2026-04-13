from __future__ import annotations

import inspect
import json
import re
import sqlite3
from datetime import date, datetime
from pathlib import Path
from typing import Any

import plotly.express as px
from fastapi import FastAPI, HTTPException
from plotly.utils import PlotlyJSONEncoder
from pydantic import BaseModel, Field

from vanna_setup import VannaSetup, build_vanna_setup
from vanna.core.user import RequestContext


BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "clinic.db"
MEMORY_SEED_FILE = BASE_DIR / "memory_seed_data.json"
MAX_QUESTION_LENGTH = 500

app = FastAPI(title="NL2SQL Clinic API", version="1.0.0")
_setup_cache: VannaSetup | None = None
_memory_seed_applied = False


class ChatRequest(BaseModel):
    question: str = Field(min_length=1, max_length=MAX_QUESTION_LENGTH)


def _to_json_value(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    try:
        return str(value)
    except Exception:
        return None


def _validate_sql(sql: str) -> tuple[bool, str]:
    if not sql or not sql.strip():
        return False, "Generated SQL is empty."
    cleaned = re.sub(r"/\*.*?\*/", " ", sql, flags=re.DOTALL)
    cleaned = re.sub(r"--.*?$", " ", cleaned, flags=re.MULTILINE).strip()
    lowered = cleaned.lower()
    compact = " ".join(cleaned.split())

    if compact.count(";") > 1 or ";" in compact[:-1]:
        return False, "Only one SQL statement is allowed."
    if not re.match(r"^\s*(select|with)\b", lowered):
        return False, "Only SELECT queries are allowed."

    blocked = [
        r"\binsert\b",
        r"\bupdate\b",
        r"\bdelete\b",
        r"\bdrop\b",
        r"\balter\b",
        r"\bcreate\b",
        r"\breplace\b",
        r"\btruncate\b",
        r"\bmerge\b",
        r"\bexec(?:ute)?\b",
        r"\bxp_",
        r"\bsp_",
        r"\bgrant\b",
        r"\brevoke\b",
        r"\bshutdown\b",
        r"\battach\b",
        r"\bdetach\b",
        r"\bpragma\b",
        r"\bvacuum\b",
        r"\bload_extension\b",
    ]
    for pattern in blocked:
        if re.search(pattern, lowered):
            return False, "Dangerous SQL content detected."

    if re.search(r"\bsqlite_master\b|\bsqlite_schema\b|\bsqlite_temp_master\b", lowered):
        return False, "System tables are not allowed."

    return True, ""


def _execute_sql(sql: str) -> tuple[list[str], list[list[Any]]]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute(sql).fetchall()
        if not rows:
            return [], []
        columns = list(rows[0].keys())
        data: list[list[Any]] = []
        for row in rows:
            data.append([_to_json_value(row[col]) for col in columns])
        return columns, data


def _build_chart(columns: list[str], rows: list[list[Any]]) -> tuple[dict[str, Any] | None, str | None]:
    if len(columns) < 2 or not rows:
        return None, None
    x_values = [r[0] for r in rows]
    y_values = [r[1] for r in rows]
    if not all(isinstance(v, (int, float)) for v in y_values if v is not None):
        return None, None
    fig = px.bar(x=x_values, y=y_values, labels={"x": columns[0], "y": columns[1]})
    return fig.to_plotly_json(), "bar"


async def _maybe_await(value: Any) -> Any:
    if inspect.isawaitable(value):
        return await value
    return value


def _load_seed_examples() -> list[dict[str, str]]:
    if not MEMORY_SEED_FILE.exists():
        return []
    try:
        data = json.loads(MEMORY_SEED_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []
    if not isinstance(data, list):
        return []
    examples: list[dict[str, str]] = []
    for item in data:
        if isinstance(item, dict):
            question = item.get("question")
            sql = item.get("sql")
            if isinstance(question, str) and isinstance(sql, str):
                examples.append({"question": question, "sql": sql})
    return examples


async def _ensure_memory_seeded(setup: VannaSetup) -> int:
    global _memory_seed_applied
    if _memory_seed_applied:
        return len(getattr(setup.memory, "_memories", []))

    seed_examples = _load_seed_examples()
    if not seed_examples:
        _memory_seed_applied = True
        return len(getattr(setup.memory, "_memories", []))

    save_method = getattr(setup.memory, "save_tool_usage", None)
    if callable(save_method):
        from vanna.core.tool import ToolContext

        user = await setup.user_resolver.resolve_user(RequestContext())
        context = ToolContext(
            user=user,
            conversation_id="runtime-memory-seed",
            request_id="runtime-memory-seed",
            agent_memory=setup.memory,
            metadata={"seeded": True},
        )
        for item in seed_examples:
            await _maybe_await(
                save_method(
                    question=item["question"],
                    tool_name="run_sql",
                    args={"sql": item["sql"]},
                    context=context,
                    success=True,
                    metadata={"seeded": True},
                )
            )

    _memory_seed_applied = True
    return len(getattr(setup.memory, "_memories", []))


def _extract_sql_candidate(response: Any) -> str:
    text_blocks: list[str] = []

    if isinstance(response, str):
        text_blocks.append(response)
    elif isinstance(response, dict):
        for key in ["sql", "content", "text", "message"]:
            value = response.get(key)
            if isinstance(value, str) and value.strip():
                text_blocks.append(value)
        tool_calls = response.get("tool_calls")
        if isinstance(tool_calls, list):
            for item in tool_calls:
                if isinstance(item, dict):
                    args = item.get("arguments", {})
                    if isinstance(args, dict) and isinstance(args.get("sql"), str):
                        return args["sql"].strip()
    else:
        for attr in ["sql", "content", "text", "message"]:
            value = getattr(response, attr, None)
            if isinstance(value, str) and value.strip():
                text_blocks.append(value)
        for item in getattr(response, "tool_calls", []) or []:
            args = getattr(item, "arguments", None)
            if isinstance(args, dict) and isinstance(args.get("sql"), str):
                return args["sql"].strip()

    for block in text_blocks:
        sql_block = re.findall(r"```sql\s*(.*?)```", block, flags=re.IGNORECASE | re.DOTALL)
        if sql_block:
            return sql_block[-1].strip()
        match = re.search(r"(?is)\b(with|select)\b.*", block)
        if match:
            return match.group(0).strip()

    return text_blocks[-1].strip() if text_blocks else ""


def _sql_prompt(question: str) -> str:
    return (
        "You are an NL2SQL expert for a SQLite clinic database.\n"
        "Schema:\n"
        "patients(id, first_name, last_name, email, phone, date_of_birth, gender, city, registered_date)\n"
        "doctors(id, name, specialization, department, phone)\n"
        "appointments(id, patient_id, doctor_id, appointment_date, status, notes)\n"
        "treatments(id, appointment_id, treatment_name, cost, duration_minutes)\n"
        "invoices(id, patient_id, invoice_date, total_amount, paid_amount, status)\n"
        "Rules:\n"
        "1) Output ONLY one valid SQLite SELECT query.\n"
        "2) No markdown, no explanation.\n"
        "3) Never use INSERT/UPDATE/DELETE/DDL/system tables.\n"
        f"Question: {question}\n"
    )


async def _generate_sql_with_vanna(setup: VannaSetup, question: str) -> str:
    prompt = _sql_prompt(question)
    llm_service = setup.llm_service
    if hasattr(llm_service, "send_request"):
        from vanna.core.llm import LlmMessage, LlmRequest

        user = await setup.user_resolver.resolve_user(request_context=RequestContext())
        request = LlmRequest(
            messages=[LlmMessage(role="user", content=prompt)],
            user=user,
            stream=False,
        )
        output = await _maybe_await(llm_service.send_request(request))
        return _extract_sql_candidate(output)

    if hasattr(llm_service, "generate_text"):
        output = await _maybe_await(llm_service.generate_text(prompt))
        return _extract_sql_candidate(output)

    agent = setup.agent
    if hasattr(agent, "send_message"):
        chunks = []
        async for component in agent.send_message(RequestContext(), prompt):
            chunks.append(_extract_sql_candidate(component))
        return "\n".join([c for c in chunks if c.strip()])

    raise RuntimeError("No compatible Vanna generation method found.")


def _get_setup() -> VannaSetup:
    global _setup_cache
    if _setup_cache is None:
        _setup_cache = build_vanna_setup()
    return _setup_cache


@app.get("/health")
def health() -> dict[str, Any]:
    db_state = "missing"
    if DB_PATH.exists():
        try:
            with sqlite3.connect(DB_PATH) as conn:
                conn.execute("SELECT 1")
            db_state = "connected"
        except Exception:
            db_state = "error"

    try:
        setup = _get_setup()
        memory_count = len(getattr(setup.memory, "_memories", []))
        vanna_state = "ready"
    except Exception:
        memory_count = 0
        vanna_state = "not_ready"

    return {
        "status": "ok",
        "database": db_state,
        "vanna": vanna_state,
        "agent_memory_items": memory_count,
    }


@app.post("/chat")
async def chat(request: ChatRequest) -> dict[str, Any]:
    question = (request.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    if len(question) > MAX_QUESTION_LENGTH:
        raise HTTPException(
            status_code=400, detail=f"Question too long (max {MAX_QUESTION_LENGTH})."
        )

    if not DB_PATH.exists():
        raise HTTPException(
            status_code=500,
            detail="clinic.db not found. Run setup_database.py first.",
        )

    try:
        setup = _get_setup()
        await _ensure_memory_seeded(setup)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Vanna setup failed: {exc}") from exc

    try:
        sql_query = (await _generate_sql_with_vanna(setup, question)).strip().rstrip(";")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Failed to generate SQL: {exc}") from exc

    is_valid, error_message = _validate_sql(sql_query)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_message)

    try:
        columns, rows = _execute_sql(sql_query)
    except sqlite3.Error as exc:
        raise HTTPException(status_code=400, detail=f"Database query failed: {exc}") from exc

    if not rows:
        return {
            "message": "No data found for this question.",
            "sql_query": sql_query,
            "columns": columns,
            "rows": rows,
            "row_count": 0,
            "chart": None,
            "chart_type": None,
        }

    chart, chart_type = _build_chart(columns, rows)
    safe_chart = None
    if chart is not None:
        safe_chart = json.loads(json.dumps(chart, cls=PlotlyJSONEncoder))
    return {
        "message": f"Found {len(rows)} row(s).",
        "sql_query": sql_query,
        "columns": columns,
        "rows": rows,
        "row_count": len(rows),
        "chart": safe_chart,
        "chart_type": chart_type,
    }
