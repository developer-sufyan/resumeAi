from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.nodes import Nodes
from app.agents.state import AgentState, has_error


def query_route(state: AgentState) -> str:
    if has_error(state):
        return "end"
    return "search" if state.get("queries") else "fallback"


def build_job_search_graph( nodes: Nodes) -> CompiledStateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("generate_queries", nodes.generate_queries)
    graph.add_node("fallback_queries", nodes.fallback_queries)
    graph.add_node("search_platforms", nodes.search_platforms)
    graph.add_node("normalize_jobs", nodes.normalize_jobs)
    graph.add_node("validate_jobs", nodes.validate_jobs)
    graph.add_node("remove_duplicates", nodes.remove_duplicates)
    graph.add_edge(START, "generate_queries")
    graph.add_conditional_edges("generate_queries", query_route, {
        "end": END, "search": "search_platforms", "fallback": "fallback_queries",
    })
    graph.add_conditional_edges("fallback_queries", has_error, {True: END, False: "search_platforms"})
    graph.add_edge("search_platforms", "normalize_jobs")
    graph.add_edge("normalize_jobs", "validate_jobs")
    graph.add_edge("validate_jobs", "remove_duplicates")
    graph.add_edge("remove_duplicates", END)
    return graph.compile()
