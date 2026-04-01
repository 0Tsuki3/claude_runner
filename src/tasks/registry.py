from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from src.tools.base import Tool

logger = logging.getLogger(__name__)


@dataclass
class TaskDefinition:
    name: str
    description: str
    system_prompt: str
    user_message_template: str
    tools: list[Tool] = field(default_factory=list)
    max_turns: int = 20

    def build_user_message(self, params: dict[str, Any] | None = None) -> str:
        if params:
            return self.user_message_template.format(**params)
        return self.user_message_template


_registry: dict[str, TaskDefinition] = {}


def register_task(task: TaskDefinition) -> None:
    if task.name in _registry:
        logger.warning("Task '%s' is being overwritten", task.name)
    _registry[task.name] = task
    logger.info("Registered task: %s", task.name)


def get_task(name: str) -> TaskDefinition | None:
    return _registry.get(name)


def list_tasks() -> list[dict[str, str]]:
    return [
        {"name": t.name, "description": t.description}
        for t in _registry.values()
    ]
