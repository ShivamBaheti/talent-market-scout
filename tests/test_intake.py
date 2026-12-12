from talent_scout.agent.nodes import (
    intake_request,
    assess_ambiguity,
)

from talent_scout.agent.routing import route_after_clarity


def test_clear_request():
    state = {
        "raw_request": "Data Analyst, Bangalore"
    }

    state.update(intake_request(state))
    state.update(assess_ambiguity(state))

    assert state["role"] == "Data Analyst"
    assert state["location"] == "Bangalore"
    assert state["request_is_clear"] is True
    assert state["clarification_questions"] == []

    assert route_after_clarity(state) == "plan_search"


def test_ambiguous_request():
    state = {
        "raw_request": "Engineer, Texas"
    }

    state.update(intake_request(state))
    state.update(assess_ambiguity(state))

    assert state["role"] == "Engineer"
    assert state["location"] == "Texas"
    assert state["request_is_clear"] is False

    assert len(state["clarification_questions"]) == 2

    assert route_after_clarity(state) == "clarify"


def test_missing_location():
    state = {
        "raw_request": "Data Analyst"
    }

    state.update(intake_request(state))
    state.update(assess_ambiguity(state))

    assert state["request_is_clear"] is False
    assert len(state["clarification_questions"]) == 1


def test_structured_input_takes_priority():
    state = {
        "raw_request": "Data Analyst, Bangalore",
        "role": "Business Analyst",
        "location": "Hyderabad",
    }

    state.update(intake_request(state))

    assert state["role"] == "Business Analyst"
    assert state["location"] == "Hyderabad"
