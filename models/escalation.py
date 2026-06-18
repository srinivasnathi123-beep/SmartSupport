from pydantic import BaseModel, Field


class EscalationBrief(BaseModel):
    ticket_id: str
    customer_id: str
    account_tier: str
    arr: int
    sla_terms: str
    csm_name: str
    csm_email: str
    escalation_reason: str
    urgency: str
    original_ticket: str
    entities_extracted: dict = Field(default_factory=dict)
    agent_results_summary: dict = Field(default_factory=dict)
    sla_breach_details: dict | None = None
    prior_incident_count: int
    churn_risk: bool
    root_cause_hypothesis: str | None = None
    recommended_action: str
    callback_number: str | None = None
