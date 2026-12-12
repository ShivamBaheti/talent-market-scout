from langgraph.types import Command

from talent_scout.agent.graph import build_graph


def test_clear_request_skips_interrupt():

    graph = build_graph(include_job_search=False)

    config = {
        "configurable": {
            "thread_id": "clear-request-test"
        }
    }

    result = graph.invoke(
        {
            "raw_request": "Data Analyst, Bangalore"
        },
        config,
    )

    assert "__interrupt__" not in result

    assert result["role"] == "Data Analyst"
    assert result["location"] == "Bangalore"

    assert result["search_plan"]["titles"] == [
        "Data Analyst"
    ]

    assert result["search_plan"]["location_query"] == "Bangalore"


def test_ambiguous_request_pauses_and_resumes():

    graph = build_graph(include_job_search=False)

    config = {
        "configurable": {
            "thread_id": "ambiguous-request-test"
        }
    }

    # First invocation: the graph should pause.
    paused_result = graph.invoke(
        {
            "raw_request": "Engineer, Texas"
        },
        config,
    )

    assert "__interrupt__" in paused_result

    interrupt_payload = paused_result["__interrupt__"][0].value

    assert interrupt_payload["type"] == "clarification"
    assert len(interrupt_payload["questions"]) == 2

    # Human provides clarification.
    answers = {
        "role": "Software Engineer",
        "location": "Austin, Texas",
    }

    # Resume using the SAME thread ID.
    resumed_result = graph.invoke(
        Command(resume=answers),
        config,
    )

    assert resumed_result["role"] == "Software Engineer"
    assert resumed_result["location"] == "Austin, Texas"

    assert resumed_result["clarification_answers"] == answers

    assert resumed_result["search_plan"]["titles"] == [
        "Software Engineer"
    ]

    assert "__interrupt__" not in resumed_result