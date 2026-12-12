from __future__ import annotations

from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class SearchPlan(TypedDict, total=False):
    """Parameters used to search for relevant job postings."""

    titles: list[str]
    location_query: str
    country_code: str
    results_per_page: int
    max_days_old: int


class JobPosting(TypedDict, total=False):
    """Normalised representation of a job posting."""

    id: str
    title: str
    company: str
    location: str
    description: str

    salary_min: float | None
    salary_max: float | None
    salary_currency: str | None
    salary_period: str | None
    salary_is_predicted: bool | None

    created_at: str | None
    url: str
    source: str


class TalentScoutState(TypedDict, total=False):
    """Shared state maintained throughout the agent workflow."""

    # 1. Original hiring request
    raw_request: str
    role: str
    location: str
    seniority: str | None
    work_mode: str | None
    currency: str
    

    # 2. Human-in-the-loop clarification
    request_is_clear: bool
    clarification_questions: list[str]
    clarification_answers: dict[str, str]

    # 3. Search planning
    search_plan: SearchPlan

    # 4. Job retrieval
    postings: list[JobPosting]
    retry_count: int
    min_postings: int
    tool_rounds: int

    # 5. Market analysis
    analysis: dict[str, Any]

    # 6. Final deliverables
    market_brief: dict[str, Any]
    markdown_brief: str

    # 7. Execution tracking
    assumptions: list[str]
    errors: list[str]

    # 8. Conversation and tool-call history
    messages: Annotated[list[AnyMessage], add_messages]
