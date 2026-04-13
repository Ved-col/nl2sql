from __future__ import annotations

import inspect
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from vanna import Agent, AgentConfig
from vanna.core.registry import ToolRegistry
from vanna.core.user import RequestContext, User, UserResolver
from vanna.integrations.google import GeminiLlmService
from vanna.integrations.local.agent_memory import DemoAgentMemory
from vanna.integrations.sqlite import SqliteRunner
from vanna.tools import RunSqlTool, VisualizeDataTool
from vanna.tools.agent_memory import (
    SaveQuestionToolArgsTool,
    SearchSavedCorrectToolUsesTool,
)


def _parse_bool(value: str | None, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on", "y"}


def _parse_csv(value: str | None, default: list[str]) -> list[str]:
    if not value:
        return default
    out = [item.strip() for item in value.split(",")]
    return [item for item in out if item]


def _call_with_supported_kwargs(factory: Any, kwargs: dict[str, Any]) -> Any:
    signature = inspect.signature(factory)
    supported = {k: v for k, v in kwargs.items() if k in signature.parameters}
    return factory(**supported)


class DefaultUserResolver(UserResolver):
    def __init__(self) -> None:
        self.user_id = os.getenv("VANNA_DEFAULT_USER_ID", "default-user")
        self.username = os.getenv("VANNA_DEFAULT_USER_NAME", "default-user")
        self.email = os.getenv("VANNA_DEFAULT_USER_EMAIL") or None
        self.groups = _parse_csv(os.getenv("VANNA_DEFAULT_USER_GROUPS"), ["user"])

    async def resolve_user(self, request_context: RequestContext) -> User:
        return User(
            id=self.user_id,
            username=self.username,
            email=self.email,
            group_memberships=self.groups,
            metadata={"source": "local-default-user"},
        )


@dataclass(frozen=True)
class VannaSetup:
    agent: Agent
    memory: DemoAgentMemory
    llm_service: GeminiLlmService
    tool_registry: ToolRegistry
    sql_runner: SqliteRunner
    user_resolver: DefaultUserResolver
    database_path: Path
    model_name: str


def build_vanna_setup() -> VannaSetup:
    load_dotenv()

    project_root = Path(__file__).resolve().parent
    database_path = Path(os.getenv("DATABASE_PATH", str(project_root / "clinic.db")))
    model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
    google_api_key = os.getenv("GOOGLE_API_KEY", "").strip()
    if not google_api_key:
        raise ValueError("GOOGLE_API_KEY is missing. Add it to .env before running.")

    llm_service = _call_with_supported_kwargs(
        GeminiLlmService,
        {"model": model_name, "api_key": google_api_key},
    )
    sql_runner = _call_with_supported_kwargs(
        SqliteRunner,
        {"database_path": str(database_path), "db_path": str(database_path)},
    )
    memory = DemoAgentMemory()

    run_sql_tool = _call_with_supported_kwargs(RunSqlTool, {"sql_runner": sql_runner})
    visualize_data_tool = VisualizeDataTool()
    save_question_tool = SaveQuestionToolArgsTool()
    search_memory_tool = SearchSavedCorrectToolUsesTool()

    tool_registry = ToolRegistry()
    groups = _parse_csv(os.getenv("VANNA_TOOL_ACCESS_GROUPS"), ["user", "admin"])
    for tool in [
        run_sql_tool,
        visualize_data_tool,
        save_question_tool,
        search_memory_tool,
    ]:
        tool_registry.register_local_tool(tool, access_groups=groups)

    config = _call_with_supported_kwargs(
        AgentConfig,
        {
            "max_tool_iterations": int(os.getenv("VANNA_MAX_TOOL_ITERATIONS", "8")),
            "stream_responses": _parse_bool(
                os.getenv("VANNA_STREAM_RESPONSES"), default=False
            ),
            "temperature": float(os.getenv("VANNA_TEMPERATURE", "0.1")),
            "max_tokens": (
                int(os.getenv("VANNA_MAX_TOKENS"))
                if os.getenv("VANNA_MAX_TOKENS")
                else None
            ),
        },
    )
    user_resolver = DefaultUserResolver()

    agent = _call_with_supported_kwargs(
        Agent,
        {
            "llm_service": llm_service,
            "tool_registry": tool_registry,
            "user_resolver": user_resolver,
            "agent_memory": memory,
            "config": config,
        },
    )

    return VannaSetup(
        agent=agent,
        memory=memory,
        llm_service=llm_service,
        tool_registry=tool_registry,
        sql_runner=sql_runner,
        user_resolver=user_resolver,
        database_path=database_path,
        model_name=model_name,
    )
