from orchestrator.state import SupportAgentState
from integrations.nebius_llm import worker_llm


def compress(state: SupportAgentState) -> str:
    parts = []
    for key in ["kb_result", "crm_result", "email_result", "web_search_result"]:
        result = state.get(key)
        if result:
            parts.append(f"{result.agent}: {result.status} confidence={result.confidence}")
    if state.get("final_response"):
        parts.append(f"final_response: {state['final_response'][:300]}")
    source = " | ".join(parts)
    llm = worker_llm()
    if llm.available and len(source) > 2000:
        return llm.text(
            "Summarize support session state for future agent turns. Preserve decisions, blockers, customer risk, and unresolved asks.",
            source,
        )[:4000]
    return source[:2000]
