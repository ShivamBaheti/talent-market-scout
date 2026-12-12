from __future__ import annotations

import json
import os

from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage,
)

from langgraph.types import interrupt

from talent_scout.agent.state import TalentScoutState
from talent_scout.agent.model import get_model_with_job_tools

from talent_scout.analysis.report_generation import (
    generate_market_brief,
)
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.prebuilt import ToolNode

from talent_scout.agent.nodes import (
    intake_request,
    assess_ambiguity,
    clarify_request,
    plan_search,
    job_search_agent,
    collect_postings,
    broaden_search,
    analyse_market,
)
from talent_scout.agent.routing import (
    route_after_clarity,
    route_after_job_search,
    route_after_postings,
)

from talent_scout.tools.adzuna import search_adzuna_jobs


def build_graph(include_job_search: bool = True):
    """Build and compile the Talent Market Scout graph."""

    builder = StateGraph(TalentScoutState)

    builder.add_node("intake_request", intake_request)
    builder.add_node("assess_ambiguity", assess_ambiguity)
    builder.add_node("clarify_request", clarify_request)
    builder.add_node("plan_search", plan_search)

    builder.add_edge(START, "intake_request")
    builder.add_edge("intake_request", "assess_ambiguity")

    builder.add_conditional_edges(
        "assess_ambiguity",
        route_after_clarity,
        {
            "clarify": "clarify_request",
            "plan_search": "plan_search",
        },
    )

    builder.add_edge("clarify_request", "plan_search")

    if include_job_search:

        builder.add_node(
            "job_search_agent",
            job_search_agent,
        )
        builder.add_node(
            "analyse_market",
            analyse_market,
        )

        builder.add_node(
            "broaden_search",
            broaden_search,
        )

        builder.add_node(
            "job_tools",
            ToolNode([search_adzuna_jobs]),
        )

        builder.add_node(
            "collect_postings",
            collect_postings,
        )

        builder.add_edge(
            "plan_search",
            "job_search_agent",
        )

        builder.add_conditional_edges(
            "job_search_agent",
            route_after_job_search,
            {
                "tools": "job_tools",
                "collect_postings": "collect_postings",
            },
        )

        builder.add_edge(
            "job_tools",
            "job_search_agent",
        )

        builder.add_conditional_edges(
            "collect_postings",
            route_after_postings,
            {
                "broaden": "broaden_search",
                "continue": "analyse_market",
            },
        )

        builder.add_edge(
            "broaden_search",
            "job_search_agent",
        )
        builder.add_edge("analyse_market", END)

    else:
        builder.add_edge("plan_search", END)

    checkpointer = MemorySaver()

    return builder.compile(checkpointer=checkpointer)


graph = build_graph()