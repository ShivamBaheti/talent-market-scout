
from talent_scout.analysis.report_generation import (
    confidence_for_count,
    format_salary_band,
    build_evidence_insights,
    render_markdown,
)

from talent_scout.schemas.brief import (
    MarketBrief,
    DemandMetrics,
    CompensationMetrics,
    SkillFrequency,
    MarketInsight,
    HiringRecommendation,
    RunNotes,
)


def make_compensation(sample_size):

    return CompensationMetrics(
        currency="INR",
        period="year",
        employer_disclosed_postings=sample_size,
        predicted_salary_postings=0,
        disclosure_share_percent=100,
        comparable_sample_size=sample_size,
        minimum=400000,
        p25=500000,
        median=650000,
        p75=800000,
        maximum=900000,
    )


def test_confidence_thresholds():

    assert confidence_for_count(5) == "Low"
    assert confidence_for_count(15) == "Medium"
    assert confidence_for_count(35) == "High"


def test_salary_band_requires_five_comparable_postings():

    compensation = make_compensation(4)

    assert format_salary_band(compensation) is None


def test_salary_band_generated_with_sufficient_data():

    compensation = make_compensation(5)

    band = format_salary_band(compensation)

    assert band == "INR 500,000–800,000 per year"


def test_insights_use_actual_posting_counts():

    metrics = {
        "demand": DemandMetrics(
            retrieved_postings=5,
            recent_postings_30d=3,
        ),
        "compensation": make_compensation(2),
    }

    skill_result = {
        "skills": [
            SkillFrequency(
                skill="SQL",
                posting_count=3,
                share_percent=60,
            )
        ]
    }

    insights = build_evidence_insights(
        metrics,
        skill_result,
    )

    assert insights[0].postings_count == 5
    assert insights[1].postings_count == 2
    assert insights[2].postings_count == 3

    assert insights[2].confidence == "Low"


def test_markdown_report_contains_required_sections():

    brief = MarketBrief(
        role="Data Analyst",
        location="Bangalore",
        summary="Sample market summary.",
        demand=DemandMetrics(
            retrieved_postings=10,
            recent_postings_30d=5,
        ),
        compensation=make_compensation(5),
        skills=[
            SkillFrequency(
                skill="SQL",
                posting_count=7,
                share_percent=70,
            )
        ],
        insights=[
            MarketInsight(
                finding="SQL appeared in seven postings.",
                confidence="Low",
                postings_count=7,
            )
        ],
        recommendations=HiringRecommendation(
            suggested_job_title="Data Analyst",
            salary_band="INR 500,000–800,000 per year",
            top_skills=["SQL"],
            rationale="SQL is frequently requested.",
        ),
        hiring_outlook="Competitive",
        hiring_outlook_reason="Directional assessment.",
        run_notes=RunNotes(
            search_retries=0,
            postings_analysed=10,
        ),
        limitations=["Sample limitation."],
    )

    markdown = render_markdown(brief)

    assert "# Talent Market Scout" in markdown
    assert "Demand and Volume" in markdown
    assert "Compensation" in markdown
    assert "Most-Requested Skills" in markdown
    assert "Evidence-Backed Insights" in markdown
    assert "Hiring Recommendations" in markdown
    assert "Hiring Outlook" in markdown
    assert "Limitations" in markdown
