from langchain_core.messages import AIMessage, HumanMessage

from scraper.agents.context import ToolContext, clear_context, set_context
from scraper.agents.graph import AgentGraph
from scraper.agents.tools.misc_tools import finish_step


class FakeModel:
    def __init__(self, replies):
        self.replies = list(replies)
        self.calls = []

    def bind_tools(self, tools):
        return self

    def invoke(self, messages):
        self.calls.append(messages)
        return self.replies.pop(0)


def test_graph_runs_tool_then_finishes():
    fake = FakeModel(
        [
            AIMessage(
                content="",
                tool_calls=[{"name": "finish_step", "args": {"summary": "done"}, "id": "1"}],
            ),
        ]
    )
    graph = AgentGraph(fake, [finish_step])
    context = ToolContext(job=type("J", (), {"id": 1})(), source=None)
    set_context(context)
    try:
        result = graph.invoke([HumanMessage(content="go")])
    finally:
        clear_context()
    assert context.finished is True
    assert context.summary == "done"
    assert result["iteration"] == 2
