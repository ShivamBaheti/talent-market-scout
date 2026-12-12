from typing import Literal

from talent_scout.agent.state import TalentScoutState


def route_after_clarity(
    state: TalentScoutState,
) -> Literal["clarify", "plan_search"]:

    if state.get("request_is_clear", False):
        return "plan_search"

    return "clarify"
def route_after_job_search(state: TalentScoutState):
    """Decide whether to execute tools or collect the results."""

    messages = state.get("messages", [])

    if not messages:
        return "collect_postings"

    last_message = messages[-1]

    if (
        getattr(last_message, "tool_calls", [])
        and state.get("tool_rounds", 0) <= 2
    ):
        return "tools"

    return "collect_postings"
from typing import Literal


def route_after_postings(
    state: TalentScoutState,
) -> Literal["broaden", "continue"]:
    """
    Decide whether to broaden the job search.

    At most two retries are permitted.
    """

    postings = state.get("postings", [])

    minimum = state.get("min_postings", 10)

    retry_count = state.get("retry_count", 0)

    if len(postings) >= minimum:
        return "continue"

    if retry_count < 2:
        return "broaden"

    # Continue even when the target is not reached.
    # The final brief must disclose the limited evidence.
    return "continue"