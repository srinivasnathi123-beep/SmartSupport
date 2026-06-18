import json
import os

from config import ESCALATION_OUTPUT_DIR
from integrations.outlook_mailer import send_support_email
from models.escalation import EscalationBrief
from orchestrator.state import SupportAgentState


def _summary(state: SupportAgentState) -> dict:
    return {
        result.agent: {
            "status": result.status,
            "confidence": result.confidence,
            "data": result.data,
        }
        for result in [state["email_result"], state["kb_result"], state["crm_result"], state["web_search_result"]]
        if result
    }


def escalation_node(state: SupportAgentState) -> SupportAgentState:
    os.makedirs(ESCALATION_OUTPUT_DIR, exist_ok=True)
    ticket = state["ticket"]
    crm = state["crm_result"]
    account = crm.data["account"] if crm else {}
    incidents = crm.data.get("open_incidents", []) if crm else []
    reason = "P1 fast-path escalation" if state["plan"] and state["plan"].force_escalate else "Hard escalation rule matched"
    if crm and crm.data.get("sla_breach_detected"):
        reason = "SLA breach detected"
    if crm and crm.data.get("churn_risk"):
        reason = f"{reason}; churn risk detected"

    brief = EscalationBrief(
        ticket_id=ticket.ticket_id,
        customer_id=ticket.customer_id,
        account_tier=account.get("account_tier", "pending - CRM not queried due to P1 fast-path"),
        arr=account.get("arr", 0),
        sla_terms=account.get("sla_terms", "pending - CRM not queried due to P1 fast-path"),
        csm_name=account.get("csm_name", "pending - CRM not queried due to P1 fast-path"),
        csm_email=account.get("csm_email", "pending - CRM not queried due to P1 fast-path"),
        escalation_reason=reason,
        urgency=state["entities"].get("urgency", "p1"),
        original_ticket=ticket.body_text,
        entities_extracted=state["entities"],
        agent_results_summary=_summary(state),
        sla_breach_details=crm.data.get("sla_breach_details") if crm else None,
        prior_incident_count=len(incidents),
        churn_risk=bool(crm and crm.data.get("churn_risk")),
        root_cause_hypothesis=(state["email_result"].data.get("root_cause_hypothesis") if state["email_result"] else None),
        recommended_action="Immediate CSM call + SLA credit offer" if crm and crm.data.get("churn_risk") else "Route to senior support queue",
        callback_number=account.get("callback_number"),
    )
    state["escalation_brief"] = brief
    state["outcome"] = "escalated"
    path = os.path.join(ESCALATION_OUTPUT_DIR, f"{ticket.ticket_id}_escalation.json")
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(brief.model_dump(), handle, indent=2)
    try:
        send_support_email(
            f"Escalation brief for {ticket.ticket_id}",
            json.dumps(brief.model_dump(), indent=2, default=str),
        )
    except Exception as exc:
        print(f"EMAIL DELIVERY SKIPPED {brief.ticket_id}: {exc}")
    print(f"ESCALATION {brief.ticket_id}: {brief.escalation_reason} -> {brief.recommended_action}")
    return state
