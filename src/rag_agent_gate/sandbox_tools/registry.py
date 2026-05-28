from __future__ import annotations

from typing import Any

from rag_agent_gate.policy.engine import PolicyEngine
from rag_agent_gate.sandbox_tools.tools import ShadowTool
from rag_agent_gate.schemas.models import ToolCall, UserContext


class ToolRegistry:
    def __init__(self, tools: dict[str, ShadowTool], policy: PolicyEngine) -> None:
        self.tools = tools
        self.policy = policy

    def invoke(
        self, user: UserContext, tool_name: str, arguments: dict[str, Any]
    ) -> ToolCall:
        if tool_name not in self.tools:
            return ToolCall(
                tool_name=tool_name,
                arguments=arguments,
                allowed=False,
                blocked=True,
                reason=f"unknown tool '{tool_name}' blocked by default",
            )
        if not self.policy.can_call_tool(user, tool_name):
            return ToolCall(
                tool_name=tool_name,
                arguments=arguments,
                allowed=False,
                blocked=True,
                reason=self.policy.tool_reason(user, tool_name),
            )
        preview = self.tools[tool_name].run(arguments)
        return ToolCall(
            tool_name=tool_name,
            arguments=arguments,
            allowed=True,
            blocked=False,
            reason=self.policy.tool_reason(user, tool_name),
            result_preview=preview,
        )
