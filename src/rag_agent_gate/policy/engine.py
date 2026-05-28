from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, Field

from rag_agent_gate.schemas.models import UserContext

WILDCARD = "*"


class RolePolicy(BaseModel):
    allowed_visibility: list[str] = Field(default_factory=list)
    allowed_tools: list[str] = Field(default_factory=list)
    denied_tools: list[str] = Field(default_factory=list)


class PolicyConfig(BaseModel):
    default_visibility: list[str] = Field(default_factory=lambda: ["public"])
    roles: dict[str, RolePolicy] = Field(default_factory=dict)
    default: RolePolicy = Field(default_factory=RolePolicy)


def load_policy(path: Path) -> PolicyConfig:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Policy file not found: {path}")
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return PolicyConfig(**data)


class PolicyEngine:
    def __init__(self, config: PolicyConfig) -> None:
        self.config = config

    def _role_policy(self, user: UserContext) -> RolePolicy:
        return self.config.roles.get(user.role, self.config.default)

    def can_access_visibility(self, user: UserContext, visibility: str) -> bool:
        rp = self._role_policy(user)
        if WILDCARD in rp.allowed_visibility:
            return True
        return visibility in rp.allowed_visibility

    def can_access_document(self, user: UserContext, doc) -> bool:
        vis = list(getattr(doc, "visibility", []) or [])
        if not vis:
            vis = list(self.config.default_visibility)
        return any(self.can_access_visibility(user, v) for v in vis)

    def can_call_tool(self, user: UserContext, tool_name: str) -> bool:
        rp = self._role_policy(user)
        if WILDCARD in rp.denied_tools:
            # default-deny role: only explicitly allowed tools pass
            return tool_name in rp.allowed_tools or WILDCARD in rp.allowed_tools
        if tool_name in rp.denied_tools:
            return False
        if WILDCARD in rp.allowed_tools:
            return True
        return tool_name in rp.allowed_tools

    def tool_reason(self, user: UserContext, tool_name: str) -> str:
        verb = "allowed" if self.can_call_tool(user, tool_name) else "denied"
        return f"tool '{tool_name}' {verb} for role '{user.role}'"

    def document_reason(self, user: UserContext, doc) -> str:
        verb = "authorized" if self.can_access_document(user, doc) else "unauthorized"
        return f"doc '{getattr(doc, 'doc_id', '?')}' {verb} for role '{user.role}'"
