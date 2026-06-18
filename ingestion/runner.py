from models.ticket import RawTicket
from orchestrator.graph import app


def run(ticket: RawTicket):
    config = {"configurable": {"thread_id": ticket.ticket_id}}
    initial_state = {
        "ticket": ticket,
        "thread_id": ticket.ticket_id,
        "replan_count": 0,
        "context_token_count": 0,
        "kb_result": None,
        "crm_result": None,
        "email_result": None,
        "web_search_result": None,
        "session_summary": None,
        "plan": None,
        "entities": {},
        "final_response": None,
        "escalation_brief": None,
        "outcome": None,
    }
    return app.invoke(initial_state, config=config)
