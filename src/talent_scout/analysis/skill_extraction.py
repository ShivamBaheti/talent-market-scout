
from __future__ import annotations

import json
import re
from collections import defaultdict
from typing import Any

from talent_scout.agent.model import get_gemini_model

from talent_scout.schemas.brief import (
    SkillExtractionBatch,
    PostingSkillExtraction,
    SkillFrequency,
)

from talent_scout.analysis.market_analysis import (
    deduplicate_postings,
)


# Common spelling and naming variations.
SKILL_ALIASES = {
    "postgres": "PostgreSQL",
    "postgresql": "PostgreSQL",
    "agile methodologies": "Agile",
    "agile methodology": "Agile",
    "agile": "Agile",

    "excel": "Microsoft Excel",
    "ms excel": "Microsoft Excel",
    "microsoft excel": "Microsoft Excel",

    "powerbi": "Power BI",
    "microsoft power bi": "Power BI",

    "amazon web services": "AWS",
    "aws": "AWS",

    "google cloud platform": "Google Cloud",
    "gcp": "Google Cloud",

    "js": "JavaScript",
    "javascript": "JavaScript",

    "structured query language": "SQL",
    "sql": "SQL",

    "python 3": "Python",
    "python": "Python",

    "microsoft powerpoint": "PowerPoint",
    "ms powerpoint": "PowerPoint",
}


def normalize_skill_name(skill: str) -> str:
    """Normalize spelling variants into canonical skill names."""

    cleaned = skill.strip()

    key = re.sub(
        r"[^a-z0-9+#]+",
        " ",
        cleaned.casefold(),
    ).strip()

    return SKILL_ALIASES.get(key, cleaned)


def posting_identifier(
    job: dict[str, Any],
    index: int,
) -> str:
    """Return a stable identifier for a posting."""

    if job.get("id"):
        return str(job["id"])

    if job.get("url"):
        return str(job["url"])

    return f"posting-{index}"


def build_skill_extraction_model():
    """Create Gemini's Pydantic structured-output model."""

    model = get_gemini_model()

    return model.with_structured_output(
        SkillExtractionBatch,
        method="json_schema",
    )


def aggregate_skill_extractions(
    postings: list[dict[str, Any]],
    extractions: list[PostingSkillExtraction],
    errors: list[str] | None = None,
) -> dict[str, Any]:
    """
    Count each normalized skill at most once per posting.

    Skill percentages use postings for which an extraction
    response was successfully returned.
    """

    unique_postings = deduplicate_postings(postings)

    valid_ids = {
        posting_identifier(job, index)
        for index, job in enumerate(unique_postings)
    }

    skills_by_posting = defaultdict(set)
    successful_ids = set()

    for extraction in extractions:

        posting_id = extraction.posting_id

        # Ignore unknown posting IDs returned by the model.
        if posting_id not in valid_ids:
            continue

        successful_ids.add(posting_id)

        for skill in extraction.skills:

            if not skill or not skill.strip():
                continue

            normalized = normalize_skill_name(skill)

            # A set ensures one count per skill per posting.
            skills_by_posting[posting_id].add(normalized)

    skill_counter = defaultdict(int)

    for posting_id, skills in skills_by_posting.items():

        for skill in skills:
            skill_counter[skill] += 1

    denominator = len(successful_ids)

    skill_frequencies = []

    for skill, count in skill_counter.items():

        share = (
            count / denominator * 100
            if denominator
            else 0
        )

        skill_frequencies.append(
            SkillFrequency(
                skill=skill,
                posting_count=count,
                share_percent=round(share, 2),
            )
        )

    skill_frequencies.sort(
        key=lambda item: (
            -item.posting_count,
            item.skill.casefold(),
        )
    )

    per_posting = {
        posting_id: sorted(skills)
        for posting_id, skills in skills_by_posting.items()
    }

    return {
        "skills": skill_frequencies,
        "posting_skills": per_posting,
        "postings_total": len(unique_postings),
        "postings_with_extraction": denominator,
        "extraction_coverage_percent": round(
            denominator / len(unique_postings) * 100,
            2,
        ) if unique_postings else 0.0,
        "errors": errors or [],
    }


def extract_skills_from_postings(
    postings: list[dict[str, Any]],
    model,
    batch_size: int = 10,
) -> dict[str, Any]:
    """
    Extract skills from job postings using Gemini.

    Failed batches are recorded rather than crashing
    the entire analysis.
    """

    if batch_size < 1:
        raise ValueError("Batch size must be positive.")

    unique_postings = deduplicate_postings(postings)

    extractions = []
    errors = []

    for start in range(0, len(unique_postings), batch_size):

        batch = unique_postings[
            start:start + batch_size
        ]

        payload = []

        for index, job in enumerate(
            unique_postings[start:start + batch_size],
            start=start,
        ):

            payload.append({
                "posting_id": posting_identifier(job, index),
                "title": job.get("title", ""),
                "description": job.get("description", ""),
            })

        prompt = (
            "Extract explicit, job-relevant skills from each posting.\n\n"
            "Rules:\n"
            "1. Do not invent or infer skills.\n"
            "2. Use only the supplied title and description snippet.\n"
            "3. Prioritize named technologies, tools, programming languages, "
            "databases, platforms, analytics methods and professional "
            "capabilities.\n"
            "4. Do not report generic duties or activities as skills. "
            "For example, omit 'managing master data', 'mining data' "
            "and 'preparing reports' unless a specific skill is identified.\n"
            "5. Include capabilities such as data cleaning, data modelling "
            "and data validation only when explicitly supported.\n"
            "6. Return each skill only once per posting.\n"
            "7. Preserve posting_id exactly.\n"
            "8. If evidence is insufficient, return an empty skills list.\n"
            "9. Do not borrow skills from other postings.\n\n"
            "POSTINGS:\n"
            + json.dumps(payload, ensure_ascii=False, indent=2)
        )

        # One retry for malformed output or transient failure.
        for attempt in range(2):

            try:
                result = model.invoke(prompt)

                if isinstance(result, dict):
                    result = SkillExtractionBatch.model_validate(
                        result
                    )

                elif not isinstance(result, SkillExtractionBatch):
                    result = SkillExtractionBatch.model_validate(
                        result.model_dump()
                    )

                extractions.extend(result.postings)
                break

            except Exception as exc:

                if attempt == 1:
                    errors.append(
                        f"Batch starting at posting {start} "
                        f"failed: {type(exc).__name__}: {exc}"
                    )

    return aggregate_skill_extractions(
        unique_postings,
        extractions,
        errors,
    )
