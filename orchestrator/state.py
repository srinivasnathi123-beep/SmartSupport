from typing import Literal, NotRequired, TypedDict

from models.agent_result import AgentResult
from models.escalation import EscalationBrief
from models.plan import OrchestratorPlan
from models.ticket import RawTicket


class SupportAgentState(TypedDict):
    ticket: RawTicket
    thread_id: str
    entities: dict
    plan: OrchestratorPlan | None
    replan_count: int
    kb_result: AgentResult | None
    crm_result: AgentResult | None
    email_result: AgentResult | None
    web_search_result: AgentResult | None
    session_summary: str | None
    context_token_count: int
    final_response: str | None
    escalation_brief: EscalationBrief | None
    outcome: Literal["resolved", "escalated", "pending_customer"] | None
    started_at: NotRequired[float]
