from mcp_servers.web_search_mcp import WebSearchMCPServer
from models.agent_result import AgentResult
from orchestrator.state import SupportAgentState


class WebSearchAgent:
    def __init__(self, web_server: WebSearchMCPServer):
        self.web_server = web_server

    def run(self, state: SupportAgentState) -> AgentResult:
        entities = state["entities"]
        query = " ".join([entities.get("product_area", ""), *entities.get("error_codes", []), "status outage"])
        results = self.web_server.search_web(query)
        third_party = bool(results and entities.get("product_area") == "fedex")
        return AgentResult(
            agent="web_search",
            data={
                "query": query,
                "results": results,
                "third_party_outage_detected": third_party,
                "source_url": results[0]["url"] if results else None,
                "service_name": "FedEx" if third_party else None,
            },
            confidence=0.8 if results else 0.0,
            status="success" if results else "not_found",
        )
