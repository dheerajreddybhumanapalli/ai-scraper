from django.conf import settings
from langchain_core.messages import AIMessage
from langgraph.graph import END, StateGraph

from .context import get_context
from .state import AgentState
from .tool_node import ToolNode


class AgentGraph:
    def __init__(self, llm, tools, max_iterations=None):
        self.max_iterations = max_iterations or settings.AGENT_MAX_ITERATIONS
        self.tools = tools
        self.model = llm.bind_tools(tools)
        self.tool_node = ToolNode(tools)
        self.graph = self._build()

    def _build(self):
        builder = StateGraph(AgentState)
        builder.add_node("agent", self._agent)
        builder.add_node("tools", self._tools)
        builder.set_entry_point("agent")
        builder.add_conditional_edges("agent", self._route_agent, {"tools": "tools", "end": END})
        builder.add_conditional_edges("tools", self._route_tools, {"agent": "agent", "end": END})
        return builder.compile()

    def _agent(self, state):
        if state.get("iteration", 0) >= self.max_iterations:
            return {
                "messages": [AIMessage(content="Iteration limit reached; stopping.")],
                "done": True,
            }
        return {
            "messages": [self.model.invoke(state["messages"])],
            "iteration": state.get("iteration", 0) + 1,
        }

    def _tools(self, state):
        return self.tool_node(state)

    def _route_agent(self, state):
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return "end"

    def _route_tools(self, state):
        if get_context().finished:
            return "end"
        return "agent"

    def invoke(self, messages):
        return self.graph.invoke({"messages": messages, "iteration": 0, "done": False})
