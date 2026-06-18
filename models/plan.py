from typing import Literal

from pydantic import BaseModel, Field


class AgentInvocation(BaseModel):
    agent: Literal["kb", "crm", "email", "web_search"]
    depends_on: list[str] = Field(default_factory=list)


class OrchestratorPlan(BaseModel):
    invocations: list[AgentInvocation] = Field(default_factory=list)
    force_escalate: bool = False
