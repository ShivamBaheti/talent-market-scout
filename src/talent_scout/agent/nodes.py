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

from talent_scout.agent.state import TalentScoutState
from talent_scout.agent.model import get_model_with_job_tools


GENERIC_ROLES = {
    "engineer",
    "developer",
    "analyst",
    "designer",
    "manager",
    "consultant",
}

BROAD_LOCATIONS = {
    "texas",
    "california",
    "florida",
    "karnataka",
    "maharashtra",
    "west bengal",
}


def intake_request(state: TalentScoutState) -> dict:
    """Extract role and location from the hiring request."""

    raw_request = (state.get("raw_request") or "").strip()

    role = (state.get("role") or "").strip()
    location = (state.get("location") or "").strip()

    if raw_request and (not role or not location):
        parts = raw_request.split(",", maxsplit=1)

        if len(parts) == 2:
            role = role or parts[0].strip()
            location = location or parts[1].strip()
        elif not role:
            role = raw_request

    return {
        "role": role,
        "location": location,
    }


def assess_ambiguity(state: TalentScoutState) -> dict:
    """Determine whether clarification is needed."""

    role = (state.get("role") or "").strip()
    location = (state.get("location") or "").strip()

    questions = []

    if not role:
        questions.append(
            "What job role are you looking to hire for?"
        )
    elif role.casefold() in GENERIC_ROLES:
        questions.append(
            f"What specific type of {role.lower()} "
            "are you looking for?"
        )

    if not location:
        questions.append(
            "Which city, state or country should we target?"
        )
    elif location.casefold() in BROAD_LOCATIONS:
        questions.append(
            f"Do you mean the entire {location} region "
            "or a specific city?"
        )

    return {
        "request_is_clear": len(questions) == 0,
        "clarification_questions": questions,
    }


def clarify_request(state: TalentScoutState) -> dict:
    """Pause execution and request human clarification."""

    answers = interrupt({
        "type": "clarification",
        "message": "Please clarify your hiring request.",
        "original_request": state.get("raw_request", ""),
        "questions": state.get("clarification_questions", []),
    })

    if not isinstance(answers, dict):
        raise ValueError(
            "Clarification answers must be a dictionary."
        )

    role = str(
        answers.get("role") or state.get("role") or ""
    ).strip()

    location = str(
        answers.get("location") or state.get("location") or ""
    ).strip()

    if not role or role.casefold() in GENERIC_ROLES:
        raise ValueError("A more specific job role is required.")

    if not location or location.casefold() in BROAD_LOCATIONS:
        raise ValueError("A more specific location is required.")

    return {
        "role": role,
        "location": location,
        "clarification_answers": {
            str(key): str(value)
            for key, value in answers.items()
        },
    }


def plan_search(state: TalentScoutState) -> dict:
    """Create the initial job search plan."""

    role = state["role"]
    location = state["location"]

    search_plan = {
        "titles": [role],
        "location_query": location,
        "country_code": os.getenv("ADZUNA_COUNTRY", "in"),
        "results_per_page": 20,
        "max_days_old": 30,
    }

    system_message = SystemMessage(
        content=(
            "You are a Talent Market Research Agent. "
            "You have access to the search_adzuna_jobs tool. "
            "You MUST use this tool to retrieve real job postings. "
            "Never invent job listings or salaries. "
            "Use the supplied search plan. "
            "Search every title in the plan. "
            "Use the exact location and country. "
            "Do not make more than two rounds of tool calls "
            "per search attempt."
        )
    )

    human_message = HumanMessage(
        content=(
            "Execute the following job search plan:\n"
            + json.dumps(search_plan, indent=2)
        )
    )

    return {
        "search_plan": search_plan,
        "messages": [system_message, human_message],
        "tool_rounds": 0,
        "retry_count": 0,
        "postings": [],
        "errors": [],
        "min_postings": state.get("min_postings", 10),
    }


def job_search_agent(state: TalentScoutState) -> dict:
    """Ask Gemini to decide which job search tools to execute."""

    model = get_model_with_job_tools()

    response = model.invoke(state.get("messages", []))

    rounds = state.get("tool_rounds", 0)

    if response.tool_calls:
        rounds += 1

    return {
        "messages": [response],
        "tool_rounds": rounds,
    }


def collect_postings(state: TalentScoutState) -> dict:
    """Extract and deduplicate job postings from tool responses."""

    postings = []
    errors = []
    seen = set()

    for message in state.get("messages", []):

        if not isinstance(message, ToolMessage):
            continue

        try:
            data = json.loads(message.content)
        except (ValueError, TypeError):
            errors.append("Invalid JSON returned by the jobs tool.")
            continue

        if not isinstance(data, dict):
            errors.append("Unexpected jobs tool response.")
            continue

        if data.get("error"):
            errors.append(str(data["error"]))
            continue

        results = data.get("results", [])

        if not isinstance(results, list):
            errors.append("Invalid job results collection.")
            continue

        for job in results:

            if not isinstance(job, dict):
                continue

            job_id = job.get("id")
            url = job.get("url")

            key = (
                str(job_id) if job_id
                else str(url) if url
                else (
                    f"{job.get('title', '')}|"
                    f"{job.get('company', '')}|"
                    f"{job.get('location', '')}"
                ).casefold()
            )

            if key in seen:
                continue

            seen.add(key)
            postings.append(job)

    if not any(
        isinstance(message, ToolMessage)
        for message in state.get("messages", [])
    ):
        errors.append("No job-search tool was executed.")

    if state.get("tool_rounds", 0) > 2:
        errors.append("Tool-call limit reached.")

    return {
        "postings": postings,
        "errors": errors,
    }


def broaden_search(state: TalentScoutState) -> dict:
    """Broaden the search, allowing at most two retries."""

    retry_count = state.get("retry_count", 0)

    if retry_count >= 2:
        raise ValueError(
            "Maximum search retries already reached."
        )

    new_retry_count = retry_count + 1

    plan = dict(state.get("search_plan", {}))

    role = state.get("role", "")
    titles = list(plan.get("titles", [role]))

    related_titles = {
        "data analyst": [
            "BI Analyst",
            "Business Intelligence Analyst",
            "Reporting Analyst",
        ],
        "software engineer": [
            "Software Developer",
            "Application Developer",
            "Backend Engineer",
        ],
        "business analyst": [
            "Business Intelligence Analyst",
            "Reporting Analyst",
        ],
    }

    alternatives = related_titles.get(role.casefold(), [])

    titles.extend(alternatives)

    if new_retry_count == 1:
        plan["max_days_old"] = 60
        plan["results_per_page"] = 30

    elif new_retry_count == 2:
        plan["max_days_old"] = 90
        plan["results_per_page"] = 50

    plan["titles"] = list(dict.fromkeys(titles))

    message = HumanMessage(
        content=(
            f"Search expansion attempt {new_retry_count}.\n"
            "The previous search returned too few postings.\n"
            "Search every title in the updated search plan.\n"
            "Keep the requested location unchanged.\n"
            "Use the jobs API and never invent results.\n\n"
            + json.dumps(plan, indent=2)
        )
    )

    return {
        "search_plan": plan,
        "retry_count": new_retry_count,
        "tool_rounds": 0,
        "messages": [message],
    }

def analyse_market(state: TalentScoutState) -> dict:
    """
    Generate the final evidence-backed market brief.
    """

    return generate_market_brief(state)