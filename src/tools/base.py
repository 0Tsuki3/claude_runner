from __future__ import annotations

import json
import logging
from abc import ABC, abstractmethod
from typing import Any

logger = logging.getLogger(__name__)


class Tool(ABC):
    """Claude tool use 用のツール定義基底クラス。

    サブクラスは name / description / input_schema / execute を実装する。
    """

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    @abstractmethod
    def description(self) -> str:
        ...

    @property
    @abstractmethod
    def input_schema(self) -> dict[str, Any]:
        """JSON Schema 形式の入力パラメータ定義。"""
        ...

    @abstractmethod
    async def execute(self, **kwargs: Any) -> str:
        """ツールを実行し、結果を文字列で返す。"""
        ...

    def to_anthropic_schema(self) -> dict[str, Any]:
        """Anthropic API に渡す tool 定義を生成する。"""
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": self.input_schema,
        }


async def execute_tool(
    tools: dict[str, Tool],
    tool_name: str,
    tool_input: dict[str, Any],
) -> str:
    """ツール名と入力を受け取り、対応するツールを実行する。"""
    tool = tools.get(tool_name)
    if tool is None:
        return json.dumps({"error": f"Unknown tool: {tool_name}"})

    try:
        result = await tool.execute(**tool_input)
        return result
    except Exception as e:
        logger.exception("Tool execution failed: %s", tool_name)
        return json.dumps({"error": str(e)})
