from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.nodes import Nodes
from app.agents.state import AgentState


def build_matching_graph(nodes: Nodes) -> CompiledStateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("score_jobs", nodes.score_jobs)
    graph.add_node("rank_jobs", nodes.rank_jobs)
    graph.add_edge(START, "score_jobs")
    graph.add_edge("score_jobs", "rank_jobs")
    graph.add_edge("rank_jobs", END)
    return graph.compile()
