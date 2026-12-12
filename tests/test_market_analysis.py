
from datetime import datetime, timezone

from talent_scout.analysis.market_analysis import (
    compute_market_metrics,
    deduplicate_postings,
)


REFERENCE_DATE = datetime(
    2026, 12, 12,
    tzinfo=timezone.utc,
)


def test_postings_are_deduplicated():

    postings = [
        {"id": "101", "title": "Analyst"},
        {"id": "101", "title": "Analyst"},
        {"id": "102", "title": "BI Analyst"},
    ]

    result = deduplicate_postings(postings)

    assert len(result) == 2


def test_demand_metrics():

    postings = [
        {
            "id": "1",
            "title": "Data Analyst",
            "company": "Company A",
            "created_at": "2026-12-10T10:00:00Z",
        },
        {
            "id": "2",
            "title": "BI Analyst",
            "company": "Company A",
            "created_at": "2026-11-01T10:00:00Z",
        },
        {
            "id": "3",
            "title": "Data Analyst",
            "company": "Company B",
            "created_at": "2026-12-11T10:00:00Z",
        },
    ]

    result = compute_market_metrics(
        postings,
        REFERENCE_DATE,
    )

    assert result["posting_count"] == 3

    demand = result["demand"]

    assert demand.retrieved_postings == 3
    assert demand.recent_postings_30d == 2

    assert demand.top_employers[0].employer == "Company A"
    assert demand.top_employers[0].posting_count == 2


def test_comparable_salary_statistics():

    postings = [
        {
            "id": "1",
            "salary_min": 6,
            "salary_max": 10,
            "salary_currency": "INR",
            "salary_period": "year",
            "salary_is_predicted": False,
        },
        {
            "id": "2",
            "salary_min": 10,
            "salary_max": 14,
            "salary_currency": "INR",
            "salary_period": "year",
            "salary_is_predicted": False,
        },
        {
            "id": "3",
            "salary_min": 100,
            "salary_max": 100,
            "salary_currency": "INR",
            "salary_period": "year",
            "salary_is_predicted": True,
        },
    ]

    result = compute_market_metrics(
        postings,
        REFERENCE_DATE,
    )

    salary = result["compensation"]

    assert salary.employer_disclosed_postings == 2
    assert salary.predicted_salary_postings == 1

    assert salary.comparable_sample_size == 2

    assert salary.median == 10.0
    assert salary.p25 == 9.0
    assert salary.p75 == 11.0

    assert salary.disclosure_share_percent == 66.67


def test_missing_salary_period_is_not_assumed():

    postings = [
        {
            "id": "1",
            "salary_min": 500000,
            "salary_max": 800000,
            "salary_currency": "INR",
            "salary_period": None,
            "salary_is_predicted": False,
        }
    ]

    result = compute_market_metrics(
        postings,
        REFERENCE_DATE,
    )

    salary = result["compensation"]

    assert salary.employer_disclosed_postings == 1
    assert salary.comparable_sample_size == 0
    assert salary.median is None
    assert salary.period is None
def test_currency_preserved_without_salary_period():

    postings = [
        {
            "id": "1",
            "salary_min": 500000,
            "salary_max": 700000,
            "salary_currency": "INR",
            "salary_period": None,
            "salary_is_predicted": False,
        }
    ]

    result = compute_market_metrics(
        postings,
        REFERENCE_DATE,
    )

    salary = result["compensation"]

    assert salary.currency == "INR"
    assert salary.period is None
    assert salary.comparable_sample_size == 0
    assert salary.median is None