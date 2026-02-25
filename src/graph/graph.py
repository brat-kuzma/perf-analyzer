"""Assembles and compiles the LangGraph analysis pipeline.

After input normalisation, log_analyzer and image_analyzer run
in parallel (fan-out), then results are merged by the aggregator.
"""
from __future__ import annotations

from langgraph.graph import END, START, StateGraph

from src.graph.nodes.aggregator import aggregator
from src.graph.nodes.image_analyzer import image_analyzer
from src.graph.nodes.input_normalizer import input_normalizer
from src.graph.nodes.log_analyzer import log_analyzer
from src.graph.nodes.recommender import recommender
from src.graph.state import AgentState, Report


def build_graph() -> StateGraph:
    g = StateGraph(AgentState)

    g.add_node("input_normalizer", input_normalizer)
    g.add_node("log_analyzer", log_analyzer)
    g.add_node("image_analyzer", image_analyzer)
    g.add_node("aggregator", aggregator)
    g.add_node("recommender", recommender)

    g.add_edge(START, "input_normalizer")

    # Fan-out: log_analyzer and image_analyzer run in parallel
    g.add_edge("input_normalizer", "log_analyzer")
    g.add_edge("input_normalizer", "image_analyzer")

    # Fan-in: both converge into aggregator
    g.add_edge("log_analyzer", "aggregator")
    g.add_edge("image_analyzer", "aggregator")

    g.add_edge("aggregator", "recommender")
    g.add_edge("recommender", END)

    return g


_compiled = build_graph().compile()


async def run_analysis(state: AgentState) -> Report:
    result = await _compiled.ainvoke(state)
    return result.get("report", Report())
