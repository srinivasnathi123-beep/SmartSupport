from time import perf_counter

from agents.crm_agent import CRMAgent
from agents.email_agent import email_agent_node
from agents.kb_agent import KBAgent
from agents.web_search_agent import WebSearchAgent
from mcp_servers.mock_crm_mcp import MockCRMMCPServer
from mcp_servers.vector_store_mcp import VectorStoreMCPServer
from mcp_servers.web_search_mcp import WebSearchMCPServer
from memory.file_checkpointer import LocalFileCheckpointer
from orchestrator.nodes.escalation import escalation_node
from orchestrator.nodes.evaluator import route_after_intake, route_from_evaluator
from orchestrator.nodes.intake import intake_node
from orchestrator.nodes.synthesizer import synthesizer_node
from orchestrator.state import SupportAgentState


class SupportGraph:
    def __init__(self):
        self.vector_server = VectorStoreMCPServer()
        self.crm_agent = CRMAgent(MockCRMMCPServer(), self.vector_server)
        self.kb_agent = KBAgent(self.vector_server)
        self.web_agent = WebSearchAgent(WebSearchMCPServer())
        self.checkpointer = LocalFileCheckpointer()
        self._compiled = self._build_langgraph()

    def _build_langgraph(self):
        try:
            from langgraph.graph import END, StateGraph
        except Exception:
            return None

        graph = StateGraph(SupportAgentState)
        graph.add_node("intake", intake_node)
        graph.add_node("email", email_agent_node)
        graph.add_node("kb", self._kb_node)
        graph.add_node("crm", self._crm_node)
        graph.add_node("web_search", self._web_node)
        graph.add_node("replan", self._replan_node)
        graph.add_node("synthesizer", self._synth_node)
        graph.add_node("escalation", escalation_node)
        graph.set_entry_point("intake")
        graph.add_conditional_edges("intake", route_after_intake, {"email": "email", "evaluator": "kb"})
        graph.add_edge("email", "kb")
        graph.add_edge("kb", "crm")
        graph.add_conditional_edges(
            "crm",
            route_from_evaluator,
            {
                "kb": "kb",
                "crm": "crm",
                "web_search": "web_search",
                "replan": "replan",
                "synthesizer": "synthesizer",
                "escalation": "escalation",
            },
        )
        graph.add_conditional_edges(
            "web_search",
            route_from_evaluator,
            {"synthesizer": "synthesizer", "escalation": "escalation", "replan": "replan"},
        )
        graph.add_edge("replan", "kb")
        graph.add_edge("synthesizer", END)
        graph.add_edge("escalation", END)
        return graph.compile()

    def _kb_node(self, state: SupportAgentState) -> SupportAgentState:
        if state["kb_result"] is None:
            state["kb_result"] = self.kb_agent.run(state)
        return state

    def _crm_node(self, state: SupportAgentState) -> SupportAgentState:
        if state["crm_result"] is None:
            state["crm_result"] = self.crm_agent.run(state)
        return state

    def _web_node(self, state: SupportAgentState) -> SupportAgentState:
        state["web_search_result"] = self.web_agent.run(state)
        return state

    def _replan_node(self, state: SupportAgentState) -> SupportAgentState:
        state["kb_result"] = None
        state["plan"].invocations = state["plan"].invocations if state["plan"] else []
        return state

    def _synth_node(self, state: SupportAgentState) -> SupportAgentState:
        return synthesizer_node(state, started_at=state.get("started_at"))

    def invoke(self, initial_state: SupportAgentState, config: dict | None = None) -> SupportAgentState:
        config = config or {"configurable": {"thread_id": initial_state["thread_id"]}}
        state = {**initial_state, "started_at": perf_counter()}
        if self._compiled:
            final_state = self._compiled.invoke(state, config=config)
        else:
            final_state = self._invoke_fallback(state)
        self.checkpointer.put(config, final_state, metadata={"outcome": final_state.get("outcome")})
        return final_state

    def _invoke_fallback(self, state: SupportAgentState) -> SupportAgentState:
        state = intake_node(state)
        if route_after_intake(state) == "email":
            state = email_agent_node(state)

        while True:
            route = route_from_evaluator(state)
            if route == "kb":
                state = self._kb_node(state)
            elif route == "crm":
                state = self._crm_node(state)
            elif route == "web_search":
                state = self._web_node(state)
            elif route == "replan":
                state = self._replan_node(state)
            elif route == "synthesizer":
                return self._synth_node(state)
            elif route == "escalation":
                return escalation_node(state)
            else:
                raise RuntimeError(f"Unknown route: {route}")


app = SupportGraph()
