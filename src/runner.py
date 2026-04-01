from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any

import anthropic

from src.config import Settings, resolve_api_key
from src.tools.base import Tool, execute_tool

logger = logging.getLogger(__name__)

MAX_AGENT_TURNS = 20


@dataclass
class RunResult:
    task_name: str
    status: str  # "success" | "error" | "max_turns_reached"
    final_text: str
    turns: int
    input_tokens: int = 0
    output_tokens: int = 0
    elapsed_seconds: float = 0.0
    error: str | None = None
    messages: list[dict[str, Any]] = field(default_factory=list)


async def run_agent(
    *,
    task_name: str,
    system_prompt: str,
    user_message: str,
    tools: list[Tool] | None = None,
    settings: Settings | None = None,
    max_turns: int = MAX_AGENT_TURNS,
) -> RunResult:
    """Claude のエージェントループを実行する。

    tool_use レスポンスが返ってくる限りツールを実行→再送信を繰り返し、
    テキスト応答が返ったら終了する。
    """
    from src.config import get_settings

    settings = settings or get_settings()
    api_key = resolve_api_key(settings)

    client = anthropic.Anthropic(api_key=api_key)

    tool_definitions = []
    tool_map: dict[str, Tool] = {}
    if tools:
        tool_definitions = [t.to_anthropic_schema() for t in tools]
        tool_map = {t.name: t for t in tools}

    messages: list[dict[str, Any]] = [
        {"role": "user", "content": user_message},
    ]

    total_input_tokens = 0
    total_output_tokens = 0
    start_time = time.time()

    for turn in range(1, max_turns + 1):
        logger.info("Turn %d/%d (task=%s)", turn, max_turns, task_name)

        try:
            api_kwargs: dict[str, Any] = {
                "model": settings.claude_model,
                "max_tokens": settings.claude_max_tokens,
                "system": system_prompt,
                "messages": messages,
            }
            if tool_definitions:
                api_kwargs["tools"] = tool_definitions

            response = client.messages.create(**api_kwargs)
        except anthropic.APIError as e:
            logger.exception("Anthropic API error on turn %d", turn)
            return RunResult(
                task_name=task_name,
                status="error",
                final_text="",
                turns=turn,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                elapsed_seconds=time.time() - start_time,
                error=str(e),
                messages=messages,
            )

        total_input_tokens += response.usage.input_tokens
        total_output_tokens += response.usage.output_tokens

        if response.stop_reason == "end_turn" or response.stop_reason != "tool_use":
            final_text = _extract_text(response)
            messages.append({"role": "assistant", "content": response.content})
            return RunResult(
                task_name=task_name,
                status="success",
                final_text=final_text,
                turns=turn,
                input_tokens=total_input_tokens,
                output_tokens=total_output_tokens,
                elapsed_seconds=time.time() - start_time,
                messages=messages,
            )

        # tool_use の場合: ツールを実行して結果を返す
        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue

            logger.info("Executing tool: %s (id=%s)", block.name, block.id)
            result_text = await execute_tool(tool_map, block.name, block.input)
            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result_text,
                }
            )

        messages.append({"role": "user", "content": tool_results})

    return RunResult(
        task_name=task_name,
        status="max_turns_reached",
        final_text=_extract_text_from_messages(messages),
        turns=max_turns,
        input_tokens=total_input_tokens,
        output_tokens=total_output_tokens,
        elapsed_seconds=time.time() - start_time,
        messages=messages,
    )


def _extract_text(response: anthropic.types.Message) -> str:
    parts = []
    for block in response.content:
        if hasattr(block, "text"):
            parts.append(block.text)
    return "\n".join(parts)


def _extract_text_from_messages(messages: list[dict[str, Any]]) -> str:
    """メッセージ履歴から最後のアシスタントテキストを取得する。"""
    for msg in reversed(messages):
        if msg.get("role") == "assistant":
            content = msg.get("content", [])
            if isinstance(content, str):
                return content
            parts = []
            for block in content:
                if hasattr(block, "text"):
                    parts.append(block.text)
            if parts:
                return "\n".join(parts)
    return ""
