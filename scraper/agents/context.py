import contextvars
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class ToolContext:
    job: Any
    source: Any
    step: Any = None
    memory: Any = None
    fetcher: Any = None
    browser: Any = None
    elastic: Any = None
    llm: Any = None
    output_dir: Path = None
    finished: bool = False
    summary: str = ""
    counters: dict = field(default_factory=dict)


_current = contextvars.ContextVar("scraper_tool_context", default=None)


def set_context(context):
    _current.set(context)


def get_context():
    context = _current.get()
    if context is None:
        raise RuntimeError("No tool context is active")
    return context


def clear_context():
    _current.set(None)
