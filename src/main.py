from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import Any

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel

from src.config import get_settings
from src.history import get_history, save_run_result
from src.runner import RunResult, run_agent
from src.tasks.example import register_example_tasks
from src.tasks.registry import get_task, list_tasks

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    register_example_tasks()
    logger.info("Claude Runner started (env=%s)", get_settings().environment)
    yield


app = FastAPI(title="Claude Runner", lifespan=lifespan)


# --- Request / Response Models ---


class RunRequest(BaseModel):
    task_name: str
    params: dict[str, Any] | None = None


class RunResponse(BaseModel):
    task_name: str
    status: str
    result: str
    turns: int
    input_tokens: int
    output_tokens: int
    elapsed_seconds: float
    error: str | None = None


# --- Endpoints ---


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/tasks")
async def tasks_list():
    return {"tasks": list_tasks()}


@app.post("/run", response_model=RunResponse)
async def run_task(req: RunRequest):
    task_def = get_task(req.task_name)
    if task_def is None:
        raise HTTPException(status_code=404, detail=f"Task not found: {req.task_name}")

    user_message = task_def.build_user_message(req.params)

    result: RunResult = await run_agent(
        task_name=task_def.name,
        system_prompt=task_def.system_prompt,
        user_message=user_message,
        tools=task_def.tools if task_def.tools else None,
        max_turns=task_def.max_turns,
    )

    await save_run_result(result)

    return RunResponse(
        task_name=result.task_name,
        status=result.status,
        result=result.final_text,
        turns=result.turns,
        input_tokens=result.input_tokens,
        output_tokens=result.output_tokens,
        elapsed_seconds=round(result.elapsed_seconds, 2),
        error=result.error,
    )


@app.get("/history")
async def history(limit: int = 20, task_name: str | None = None):
    records = await get_history(limit=limit, task_name=task_name)
    return {"history": records}


@app.post("/run/scheduler")
async def run_from_scheduler(request: Request):
    """Cloud Scheduler からの呼び出し用。

    Body に {"task_name": "...", "params": {...}} を受け取る。
    Cloud Scheduler は OIDC トークン付きで POST してくる想定。
    """
    body = await request.json()
    task_name = body.get("task_name")
    if not task_name:
        raise HTTPException(status_code=400, detail="task_name is required")

    return await run_task(RunRequest(task_name=task_name, params=body.get("params")))
