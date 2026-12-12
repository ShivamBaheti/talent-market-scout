
from talent_scout.analysis.skill_extraction import (
    normalize_skill_name,
    aggregate_skill_extractions,
)

from talent_scout.schemas.brief import (
    PostingSkillExtraction,
)


def test_postgres_variants_are_merged():

    assert normalize_skill_name("Postgres") == "PostgreSQL"
    assert normalize_skill_name("PostgreSQL") == "PostgreSQL"


def test_powerbi_variants_are_merged():

    assert normalize_skill_name("PowerBI") == "Power BI"
    assert normalize_skill_name("Microsoft Power BI") == "Power BI"


def test_skill_counted_once_per_posting():

    postings = [
        {"id": "1"},
        {"id": "2"},
        {"id": "3"},
    ]

    extractions = [
        PostingSkillExtraction(
            posting_id="1",
            skills=["Python", "Python", "Postgres"],
        ),
        PostingSkillExtraction(
            posting_id="2",
            skills=["Python", "PostgreSQL"],
        ),
        PostingSkillExtraction(
            posting_id="3",
            skills=["SQL"],
        ),
    ]

    result = aggregate_skill_extractions(
        postings,
        extractions,
    )

    frequencies = {
        item.skill: item.posting_count
        for item in result["skills"]
    }

    assert frequencies["Python"] == 2
    assert frequencies["PostgreSQL"] == 2
    assert frequencies["SQL"] == 1


def test_skill_share_percentage():

    postings = [
        {"id": "1"},
        {"id": "2"},
        {"id": "3"},
        {"id": "4"},
    ]

    extractions = [
        PostingSkillExtraction(
            posting_id="1",
            skills=["Python"],
        ),
        PostingSkillExtraction(
            posting_id="2",
            skills=["Python"],
        ),
        PostingSkillExtraction(
            posting_id="3",
            skills=["SQL"],
        ),
        PostingSkillExtraction(
            posting_id="4",
            skills=[],
        ),
    ]

    result = aggregate_skill_extractions(
        postings,
        extractions,
    )

    python = next(
        item for item in result["skills"]
        if item.skill == "Python"
    )

    assert python.posting_count == 2
    assert python.share_percent == 50.0


def test_unknown_posting_ids_are_ignored():

    postings = [
        {"id": "1"},
    ]

    extractions = [
        PostingSkillExtraction(
            posting_id="999",
            skills=["Python"],
        ),
    ]

    result = aggregate_skill_extractions(
        postings,
        extractions,
    )

    assert result["skills"] == []
    assert result["postings_with_extraction"] == 0


def test_extraction_coverage_is_tracked():

    postings = [
        {"id": "1"},
        {"id": "2"},
        {"id": "3"},
    ]

    extractions = [
        PostingSkillExtraction(
            posting_id="1",
            skills=["Python"],
        ),
        PostingSkillExtraction(
            posting_id="2",
            skills=["SQL"],
        ),
    ]

    result = aggregate_skill_extractions(
        postings,
        extractions,
    )

    assert result["postings_total"] == 3
    assert result["postings_with_extraction"] == 2
    assert result["extraction_coverage_percent"] == 66.67
