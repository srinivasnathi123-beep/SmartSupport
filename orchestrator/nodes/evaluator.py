from config import CHURN_RISK_INCIDENT_COUNT, KB_CONFIDENCE_THRESHOLD, MAX_REPLAN_COUNT
from orchestrator.state import SupportAgentState


def route_after_intake(state: SupportAgentState) -> str:
    ticket = state["ticket"]
    if ticket.attachment_paths or ticket.audio_path:
        return "email"
    return "evaluator"


def _sla_breach(state: SupportAgentState) -> bool:
    result = state["crm_result"]
    return bool(result and result.data.get("sla_breach_detected"))


def _churn_risk(state: SupportAgentState) -> bool:
    result = state["crm_result"]
    return bool(result and result.data.get("churn_risk"))


def _risk_signals_hard(entities: dict) -> bool:
    hard = {"legal_language", "explicit_escalation", "security_mention", "contract_threat"}
    return bool(hard.intersection(entities.get("risk_signals", [])))


def _multi_turn_failed(state: SupportAgentState) -> bool:
    return state["ticket"].session_count >= CHURN_RISK_INCIDENT_COUNT and state["final_response"] is None


def _insufficient_results(state: SupportAgentState) -> bool:
    kb = state["kb_result"]
    crm = state["crm_result"]
    return bool(kb and crm and kb.status == "not_found" and crm.status == "not_found")


def route_from_evaluator(state: SupportAgentState) -> str:
    entities = state["entities"]
    plan = state["plan"]

    if plan and plan.force_escalate:
        return "escalation"
    if _sla_breach(state):
        return "escalation"
    if _churn_risk(state):
        return "escalation"
    if _risk_signals_hard(entities):
        return "escalation"
    if state["replan_count"] >= MAX_REPLAN_COUNT:
        return "escalation"
    if _multi_turn_failed(state):
        return "escalation"

    pending = {item.agent for item in plan.invocations} if plan else set()
    if state["kb_result"] is None and "kb" in pending:
        return "kb"
    if state["crm_result"] is None and "crm" in pending:
        return "crm"

    kb = state["kb_result"]
    if kb and kb.confidence < KB_CONFIDENCE_THRESHOLD and state["web_search_result"] is None:
        return "web_search"

    if _insufficient_results(state) and state["replan_count"] < MAX_REPLAN_COUNT:
        state["replan_count"] += 1
        return "replan"

    return "synthesizer"
