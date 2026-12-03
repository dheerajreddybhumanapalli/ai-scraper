import logging

from langchain_core.tools import tool

from scraper.agents.context import get_context

logger = logging.getLogger(__name__)


@tool
def print_data(text: str) -> str:
    """Log a short message for debugging. Never pass large payloads."""
    logger.info("agent: %s", text[:2000])
    return "logged"


@tool
def cleanup() -> str:
    """Close the browser session and free temporary resources."""
    context = get_context()
    if context.browser is not None:
        try:
            context.browser.close()
        except Exception as exc:  # pragma: no cover - defensive
            logger.warning("browser close failed: %s", exc)
    return "cleaned up"


@tool
def finish_step(summary: str) -> str:
    """Declare the current step finished. Call exactly once when done."""
    context = get_context()
    context.finished = True
    context.summary = summary
    return "step finished"
