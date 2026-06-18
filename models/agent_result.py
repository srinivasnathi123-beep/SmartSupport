from typing import Literal

from pydantic import BaseModel, Field


class AgentResult(BaseModel):
    agent: str
    data: dict = Field(default_factory=dict)
    confidence: float
    status: Literal["success", "not_found", "failed"]
    error: str | None = None
