from langchain_core.messages import ToolMessage


class ToolNode:
    def __init__(self, tools):
        self.tools_by_name = {tool.name: tool for tool in tools}

    def __call__(self, state):
        messages = []
        last = state["messages"][-1]
        calls = getattr(last, "tool_calls", None) or []
        for call in calls:
            tool = self.tools_by_name.get(call["name"])
            if tool is None:
                content = f"Error: unknown tool {call['name']!r}"
            else:
                try:
                    content = tool.invoke(call["args"])
                except Exception as exc:
                    content = f"Error: {type(exc).__name__}: {exc}"
            messages.append(ToolMessage(content=str(content), tool_call_id=call["id"]))
        return {"messages": messages, "iteration": state.get("iteration", 0) + 1}
