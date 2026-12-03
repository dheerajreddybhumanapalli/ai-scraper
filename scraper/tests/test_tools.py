import fakeredis
import pytest

from scraper.agents.context import ToolContext, clear_context, set_context
from scraper.agents.tools.fetch_tools import parse_response
from scraper.agents.tools.misc_tools import finish_step
from scraper.services.memory import Memory


def make_context(records=None):
    memory = Memory(client=fakeredis.FakeRedis(decode_responses=True))
    context = ToolContext(job=type("J", (), {"id": 5})(), source=None, memory=memory)
    if records is not None:
        memory.set(5, "current_response", records)
    return context


@pytest.mark.parametrize(
    "body,expected",
    [
        ('[{"a": 1}]', 1),
        ('{"results": [{"a": 1}, {"a": 2}]}', 2),
        ("a,b\n1,2\n3,4\n", 2),
    ],
)
def test_parse_response_formats(body, expected):
    context = make_context(body)
    set_context(context)
    try:
        result = parse_response.invoke({"source_key": "current_response"})
    finally:
        clear_context()
    assert result == f"Parsed {expected} records into key extracted_data"


def test_finish_step_sets_context():
    context = make_context()
    set_context(context)
    try:
        assert finish_step.invoke({"summary": "ok"}) == "step finished"
    finally:
        clear_context()
    assert context.finished is True
    assert context.summary == "ok"


def test_shared_memory_roundtrip():
    from scraper.agents.tools.memory_tools import shared_memory

    context = make_context()
    set_context(context)
    try:
        assert (
            shared_memory.invoke({"action": "set", "key": "rows", "value": "[1, 2]"})
            == '{"stored": "rows"}'
        )
        assert shared_memory.invoke({"action": "get", "key": "rows"}) == "[1, 2]"
        assert shared_memory.invoke({"action": "keys"}) == '["rows"]'
    finally:
        clear_context()
