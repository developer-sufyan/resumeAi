from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph

from app.agents.nodes import Nodes
from app.agents.state import AgentState, has_error


def build_resume_graph(nodes: Nodes) -> CompiledStateGraph:
    graph = StateGraph(AgentState)
    steps = ["load_resume", "extract_resume", "parse_resume", "validate_resume"]
    for name in steps:
        graph.add_node(name, getattr(nodes, name))
    graph.add_edge(START, steps[0])
    for current, following in zip(steps, steps[1:]):
        graph.add_conditional_edges(current, has_error, {True: END, False: following})
    graph.add_edge(steps[-1], END)
    return graph.compile()
