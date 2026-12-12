from talent_scout.agent.nodes import broaden_search
from talent_scout.agent.routing import route_after_postings


def test_sufficient_postings_continue():

    state = {
        "postings": [{"id": str(i)} for i in range(15)],
        "min_postings": 10,
        "retry_count": 0,
    }

    assert route_after_postings(state) == "continue"


def test_insufficient_postings_trigger_retry():

    state = {
        "postings": [{"id": "1"}],
        "min_postings": 10,
        "retry_count": 0,
    }

    assert route_after_postings(state) == "broaden"


def test_maximum_retries_continue_with_available_data():

    state = {
        "postings": [{"id": "1"}],
        "min_postings": 10,
        "retry_count": 2,
    }

    assert route_after_postings(state) == "continue"


def test_first_retry_expands_titles():

    state = {
        "role": "Data Analyst",
        "location": "Bangalore",
        "retry_count": 0,
        "tool_rounds": 1,
        "search_plan": {
            "titles": ["Data Analyst"],
            "location_query": "Bangalore",
            "country_code": "in",
            "results_per_page": 20,
            "max_days_old": 30,
        },
    }

    result = broaden_search(state)

    plan = result["search_plan"]

    assert result["retry_count"] == 1
    assert "BI Analyst" in plan["titles"]
    assert "Reporting Analyst" in plan["titles"]
    assert plan["location_query"] == "Bangalore"
    assert plan["max_days_old"] == 60
    assert result["tool_rounds"] == 0


def test_second_retry_expands_date_range():

    state = {
        "role": "Data Analyst",
        "location": "Bangalore",
        "retry_count": 1,
        "tool_rounds": 1,
        "search_plan": {
            "titles": ["Data Analyst", "BI Analyst"],
            "location_query": "Bangalore",
            "country_code": "in",
            "results_per_page": 30,
            "max_days_old": 60,
        },
    }

    result = broaden_search(state)

    assert result["retry_count"] == 2
    assert result["search_plan"]["max_days_old"] == 90
    assert result["search_plan"]["results_per_page"] == 50
    assert result["search_plan"]["location_query"] == "Bangalore"