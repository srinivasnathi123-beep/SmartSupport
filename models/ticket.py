from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class RawTicket(BaseModel):
    ticket_id: str
    customer_id: str
    channel: Literal["email", "servicenow"]
    body_text: str
    attachment_paths: list[str] = Field(default_factory=list)
    audio_path: str | None = None
    timestamp: datetime
    session_count: int = 1
