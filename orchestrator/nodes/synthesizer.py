import json
import os
from time import perf_counter

from config import RESPONSE_OUTPUT_DIR
from integrations.nebius_llm import worker_llm
from integrations.outlook_mailer import send_support_email
from orchestrator.state import SupportAgentState


def synthesizer_node(state: SupportAgentState, started_at: float | None = None) -> SupportAgentState:
    os.makedirs(RESPONSE_OUTPUT_DIR, exist_ok=True)
    ticket = state["ticket"]
    crm = state["crm_result"]
    kb = state["kb_result"]
    web = state["web_search_result"]
    account = crm.data["account"] if crm else {}

    llm = worker_llm()
    if llm.available:
        response = llm.text(
            "Write concise, accurate B2B support replies. Do not invent actions or SLA commitments.",
            json.dumps(
                {
                    "ticket": ticket.model_dump(mode="json"),
                    "entities": state["entities"],
                    "crm": crm.model_dump(mode="json") if crm else None,
                    "kb": kb.model_dump(mode="json") if kb else None,
                    "web": web.model_dump(mode="json") if web else None,
                },
                indent=2,
            ),
        )
    elif web and web.data.get("third_party_outage_detected"):
        response = (
            f"We found signs of a {web.data['service_name']} service issue that matches your report. "
            f"Our team recommends monitoring {web.data['source_url']} while retrying affected requests with backoff. "
            "We will continue tracking the incident and update you when service stabilizes."
        )
    elif kb and kb.data.get("results"):
        top = kb.data["results"][0]
        prior = crm.data.get("prior_ticket") if crm else None
        response = (
            f"We reviewed your {state['entities']['product_area']} issue and found a matching support article: "
            f"{top['content'].splitlines()[0]}. "
        )
        if prior:
            response += f"This resembles your prior ticket {prior['ticket_id']}, which was resolved by {prior['resolution']}. "
        response += "Please apply the recommended remediation steps and reply if the behavior continues."
    else:
        response = "We reviewed the ticket and need one more detail to proceed: please share the exact error message and timestamp."

    state["final_response"] = response
    state["outcome"] = (
        "resolved"
        if (kb and kb.confidence >= 0.65) or (web and web.data.get("third_party_outage_detected"))
        else "pending_customer"
    )
    payload = {
        "ticket_id": ticket.ticket_id,
        "customer_id": ticket.customer_id,
        "outcome": state["outcome"],
        "final_response": response,
        "contributing_agents": [
            result.agent
            for result in [state["email_result"], state["kb_result"], state["crm_result"], state["web_search_result"]]
            if result
        ],
        "confidence_scores": {
            result.agent: result.confidence
            for result in [state["email_result"], state["kb_result"], state["crm_result"], state["web_search_result"]]
            if result
        },
        "execution_time_ms": round((perf_counter() - started_at) * 1000) if started_at else None,
        "tone_context": account.get("account_tier"),
    }
    path = os.path.join(RESPONSE_OUTPUT_DIR, f"{ticket.ticket_id}_response.json")
    try:
        send_support_email(f"Support response for {ticket.ticket_id}", response)
        payload["email_delivery"] = "sent"
    except Exception as exc:
        payload["email_delivery"] = f"skipped: {exc}"
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2)
    return state
