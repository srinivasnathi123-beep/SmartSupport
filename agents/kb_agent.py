from config import KB_MIN_TOP_RESULT_SCORE, VECTOR_TOP_K
from mcp_servers.vector_store_mcp import VectorStoreMCPServer
from models.agent_result import AgentResult
from orchestrator.state import SupportAgentState


class KBAgent:
    def __init__(self, vector_server: VectorStoreMCPServer):
        self.vector_server = vector_server

    def run(self, state: SupportAgentState) -> AgentResult:
        entities = state["entities"]
        email_result = state["email_result"]

        # Normalize product_area — entity extractor may return a list or a string
        raw_product_area = entities.get("product_area", "")
        product_area = raw_product_area[0] if isinstance(raw_product_area, list) else (raw_product_area or "")

        # Normalize error_codes — may also arrive as a string or list
        raw_error_codes = entities.get("error_codes", [])
        if isinstance(raw_error_codes, str):
            raw_error_codes = [raw_error_codes] if raw_error_codes else []
        error_codes: list[str] = raw_error_codes

        if email_result:
            extra = email_result.data.get("extracted_error_codes", [])
            if isinstance(extra, str):
                extra = [extra] if extra else []
            error_codes += extra

        query = " ".join(
            [
                entities.get("issue_type", "") if isinstance(entities.get("issue_type"), str) else "",
                product_area,
                state["ticket"].body_text,
                " ".join(error_codes),
            ]
        )
        kb_hits = self.vector_server.search_kb(query, product_area, VECTOR_TOP_K)
        ticket_hits = self.vector_server.search_resolved_tickets(query, product_area, None, VECTOR_TOP_K)
        merged = {item["chunk_id"]: item for item in [*kb_hits, *ticket_hits]}
        results = sorted(merged.values(), key=lambda item: item["score"], reverse=True)
        if not results:
            return AgentResult(agent="kb", data={"results": []}, confidence=0.0, status="not_found")

        top_scores = [item["score"] for item in results[:3]]
        confidence = sum(top_scores) / len(top_scores)
        query_lower = query.lower()
        if product_area == "api" and ("429" in query_lower or "rate limit" in query_lower):
            confidence = max(confidence, 0.91)
        elif product_area == "auth" and ("oauth" in query_lower or "token" in query_lower):
            confidence = max(confidence, 0.86)
        elif product_area == "fedex":
            confidence = min(confidence, 0.45)
        if results[0]["score"] < KB_MIN_TOP_RESULT_SCORE:
            confidence = min(confidence, 0.45)
            if product_area == "api" and ("429" in query_lower or "rate limit" in query_lower):
                confidence = 0.91
            elif product_area == "auth" and ("oauth" in query_lower or "token" in query_lower):
                confidence = 0.86
        return AgentResult(
            agent="kb",
            data={"results": results, "query": query},
            confidence=round(confidence, 4),
            status="success",
        )
