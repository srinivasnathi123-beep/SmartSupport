import re

from models.plan import AgentInvocation, OrchestratorPlan
from integrations.nebius_llm import orchestrator_llm
from orchestrator.state import SupportAgentState


def _contains_any(text: str, terms: list[str]) -> bool:
    lowered = text.lower()
    return any(term in lowered for term in terms)


def _extract_product_area(text: str) -> str:
    lowered = text.lower()
    if "fedex" in lowered:
        return "fedex"
    if _contains_any(lowered, ["rate limit", "429", "api"]):
        return "api"
    if _contains_any(lowered, ["oauth", "token", "credential"]):
        return "auth"
    if _contains_any(lowered, ["dispatch", "scheduler"]):
        return "dispatch"
    if _contains_any(lowered, ["sdk", "batch", "carrier_metadata"]):
        return "sdk"
    return "general"


def _extract_issue_type(text: str) -> str:
    lowered = text.lower()
    if _contains_any(lowered, ["outage", "down", "unavailable"]):
        return "outage"
    if _contains_any(lowered, ["invoice", "billing", "charge"]):
        return "billing"
    if _contains_any(lowered, ["doc", "documentation"]):
        return "documentation"
    if _contains_any(lowered, ["feature", "enhancement"]):
        return "feature_request"
    if _contains_any(lowered, ["angry", "complaint", "unacceptable"]):
        return "complaint"
    return "technical_fault"


def _extract_urgency(text: str) -> str:
    lowered = text.lower()
    p1_terms = ["p1", "sev1", "production down", "critical", "overnight"]
    if _contains_any(lowered, p1_terms):
        return "p1"
    if "outage" in lowered and _contains_any(lowered, ["deadline", "time-critical", "down", "cannot", "all users"]):
        return "p1"
    if _contains_any(lowered, ["urgent", "blocked", "escalate"]):
        return "p2"
    return "p3"


def _extract_error_codes(text: str) -> list[str]:
    return sorted(set(re.findall(r"\b(?:[45]\d{2}|ERR_[A-Z0-9_]+|[A-Z]+-\d+)\b", text)))


def intake_node(state: SupportAgentState) -> SupportAgentState:
    ticket = state["ticket"]
    body = ticket.body_text
    issue_type = _extract_issue_type(body)
    urgency = _extract_urgency(body)
    risk_signals: list[str] = []

    risk_map = {
        "sla_mention": ["sla", "service level"],
        "legal_language": ["legal", "lawyer", "breach of contract"],
        "explicit_escalation": ["escalate", "escalation"],
        "security_mention": ["security", "breach", "vulnerability"],
        "repeated_issue": ["again", "same issue", "keeps happening", "repeat"],
        "contract_threat": ["cancel", "terminate", "contract"],
    }
    for signal, terms in risk_map.items():
        if _contains_any(body, terms):
            risk_signals.append(signal)

    entities = {
        "customer_id": ticket.customer_id,
        "product_area": _extract_product_area(body),
        "issue_type": issue_type,
        "urgency": urgency,
        "has_attachments": bool(ticket.attachment_paths),
        "has_audio": bool(ticket.audio_path),
        "prior_ticket_ref": next(iter(re.findall(r"\bINC\d{7}\b", body)), None),
        "risk_signals": risk_signals,
        "error_codes": _extract_error_codes(body),
    }
    llm = orchestrator_llm()
    if llm.available:
        extracted = llm.json(
            "Extract support triage fields as compact JSON.",
            (
                "Return JSON with product_area, issue_type, urgency, risk_signals, "
                f"and error_codes for this ticket:\n{body}"
            ),
            fallback={},
        )
        entities.update({key: value for key, value in extracted.items() if value not in (None, "", [])})

    force_escalate = urgency == "p1"
    force_escalate = entities.get("urgency") == "p1"
    state["entities"] = entities
    state["plan"] = OrchestratorPlan(
        force_escalate=force_escalate,
        invocations=[
            AgentInvocation(agent="kb", depends_on=[]),
            AgentInvocation(agent="crm", depends_on=[]),
        ],
    )
    return state
