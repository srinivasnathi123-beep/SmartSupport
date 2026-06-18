from config import CHURN_RISK_ARR_THRESHOLD, CHURN_RISK_INCIDENT_COUNT
from mcp_servers.mock_crm_mcp import MockCRMMCPServer
from mcp_servers.vector_store_mcp import VectorStoreMCPServer
from models.agent_result import AgentResult
from orchestrator.state import SupportAgentState


class CRMAgent:
    def __init__(self, crm_server: MockCRMMCPServer, vector_server: VectorStoreMCPServer):
        self.crm_server = crm_server
        self.vector_server = vector_server

    def run(self, state: SupportAgentState) -> AgentResult:
        customer_id = state["ticket"].customer_id
        entities = state["entities"]
        account = self.crm_server.get_account(customer_id)
        incidents = self.crm_server.get_open_incidents(customer_id)
        history = self.crm_server.get_ticket_history(customer_id)
        prior_ticket = None
        semantic_match = None

        if entities.get("prior_ticket_ref"):
            try:
                prior_ticket = self.crm_server.get_ticket(entities["prior_ticket_ref"])
            except KeyError:
                prior_ticket = None

        semantic_mode = (
            "repeated_issue" in entities.get("risk_signals", [])
            or (entities.get("prior_ticket_ref") is None and "again" in state["ticket"].body_text.lower())
        )
        if semantic_mode:
            matches = self.vector_server.search_resolved_tickets(
                state["ticket"].body_text,
                product_area=entities.get("product_area"),
                customer_id=customer_id,
                top_k=1,
            )
            if matches:
                semantic_match = matches[0]
                prior_ticket = self.crm_server.get_ticket(matches[0]["ticket_id"])

        sla = self.crm_server.check_sla_breach(customer_id)
        churn_risk = account.arr >= CHURN_RISK_ARR_THRESHOLD and len(incidents) >= CHURN_RISK_INCIDENT_COUNT

        return AgentResult(
            agent="crm",
            data={
                "account": account.model_dump(),
                "open_incidents": [item.model_dump() for item in incidents],
                "ticket_history": [item.model_dump() for item in history],
                "prior_ticket": prior_ticket.model_dump() if prior_ticket else None,
                "semantic_match": semantic_match,
                "sla_breach_detected": sla.breach,
                "sla_breach_details": sla.model_dump() if sla.breach else None,
                "churn_risk": churn_risk,
            },
            confidence=0.95,
            status="success",
        )
