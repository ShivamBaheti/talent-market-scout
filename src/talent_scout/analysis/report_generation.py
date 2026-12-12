
from __future__ import annotations

import json
from typing import Any

from talent_scout.agent.model import get_gemini_model

from talent_scout.schemas.brief import (
    MarketBrief,
    MarketNarrative,
    MarketInsight,
    HiringRecommendation,
    RunNotes,
)

from talent_scout.analysis.market_analysis import (
    compute_market_metrics,
)

from talent_scout.analysis.skill_extraction import (
    build_skill_extraction_model,
    extract_skills_from_postings,
    posting_identifier,
)


def confidence_for_count(count: int) -> str:
    """Assign confidence based on supporting posting count."""

    if count >= 30:
        return "High"

    if count >= 10:
        return "Medium"

    return "Low"


def format_salary_band(compensation) -> str | None:
    """
    Only recommend a salary band when there are
    at least five comparable disclosed salary records.
    """

    if compensation.comparable_sample_size < 5:
        return None

    if (
        not compensation.currency
        or not compensation.period
        or compensation.p25 is None
        or compensation.p75 is None
    ):
        return None

    return (
        f"{compensation.currency} "
        f"{compensation.p25:,.0f}–{compensation.p75:,.0f} "
        f"per {compensation.period}"
    )


def build_evidence_insights(
    metrics: dict[str, Any],
    skill_result: dict[str, Any],
) -> list[MarketInsight]:
    """
    Generate evidence-counted insights deterministically.

    The LLM does not decide the numerical posting counts.
    """

    demand = metrics["demand"]
    compensation = metrics["compensation"]

    total = demand.retrieved_postings

    insights = []

    if total:

        insights.append(
            MarketInsight(
                finding=(
                    f"{total} unique job postings were retrieved; "
                    f"{demand.recent_postings_30d} were posted "
                    "within the last 30 days."
                ),
                confidence=confidence_for_count(total),
                postings_count=total,
                caveat=(
                    "This is an Adzuna indexed sample, "
                    "not a census of all vacancies."
                ),
            )
        )

        disclosed = compensation.employer_disclosed_postings

        insights.append(
            MarketInsight(
                finding=(
                    f"Employer-disclosed salary information was "
                    f"available in {disclosed} of {total} postings "
                    f"({compensation.disclosure_share_percent}%)."
                ),
                confidence=confidence_for_count(disclosed),
                postings_count=disclosed,
                caveat=compensation.comparability_note,
            )
        )

    # Only the five most frequent skills are highlighted.
    for skill in skill_result.get("skills", [])[:5]:

        insights.append(
            MarketInsight(
                finding=(
                    f"{skill.skill} appeared in "
                    f"{skill.posting_count} successfully analysed "
                    f"postings ({skill.share_percent}%)."
                ),
                confidence=confidence_for_count(
                    skill.posting_count
                ),
                postings_count=skill.posting_count,
                caveat=(
                    "Skill extraction is limited to the available "
                    "job-description snippets."
                ),
            )
        )

    return insights


def render_markdown(brief: MarketBrief) -> str:
    """Render a validated MarketBrief into readable Markdown."""

    demand = brief.demand
    compensation = brief.compensation
    recommendations = brief.recommendations
    notes = brief.run_notes

    lines = [
        "# Talent Market Scout — Market Brief",
        "",
        f"**Role:** {brief.role}",
        f"**Location:** {brief.location}",
        "",
        "## Executive Summary",
        "",
        brief.summary,
        "",
        "## 1. Demand and Volume",
        "",
        f"- Unique postings retrieved: {demand.retrieved_postings}",
        f"- Postings from last 30 days: {demand.recent_postings_30d}",
        "",
        "### Top Employers",
        "",
    ]

    if demand.top_employers:
        for employer in demand.top_employers:
            lines.append(
                f"- {employer.employer}: "
                f"{employer.posting_count} postings"
            )
    else:
        lines.append("- No employer frequency data available.")

    lines.extend([
        "",
        "## 2. Compensation",
        "",
        f"- Currency: {compensation.currency or 'Not established'}",
        f"- Pay period: {compensation.period or 'Not established'}",
        f"- Employer-disclosed salaries: "
        f"{compensation.employer_disclosed_postings}",
        f"- Predicted salary postings: "
        f"{compensation.predicted_salary_postings}",
        f"- Disclosure share: "
        f"{compensation.disclosure_share_percent}%",
        f"- Comparable salary sample: "
        f"{compensation.comparable_sample_size}",
        "",
    ])

    if compensation.median is not None:
        lines.extend([
            f"- Minimum: {compensation.minimum:,.2f}",
            f"- 25th percentile: {compensation.p25:,.2f}",
            f"- Median: {compensation.median:,.2f}",
            f"- 75th percentile: {compensation.p75:,.2f}",
            f"- Maximum: {compensation.maximum:,.2f}",
        ])
    else:
        lines.append(
            "Comparable salary percentiles are unavailable."
        )

    lines.extend([
        "",
        f"*{compensation.comparability_note}*",
        "",
        "## 3. Most-Requested Skills",
        "",
        "| Skill | Postings | Share |",
        "|---|---:|---:|",
    ])

    for skill in brief.skills:
        lines.append(
            f"| {skill.skill} | "
            f"{skill.posting_count} | "
            f"{skill.share_percent}% |"
        )

    if not brief.skills:
        lines.append(
            "| No sufficiently supported skills | 0 | 0% |"
        )

    lines.extend([
        "",
        "## 4. Evidence-Backed Insights",
        "",
    ])

    for insight in brief.insights:
        lines.extend([
            (
                f"- **[{insight.confidence}]** "
                f"{insight.finding} "
                f"({insight.postings_count} supporting postings)"
            ),
        ])

        if insight.caveat:
            lines.append(f"  - Caveat: {insight.caveat}")

    lines.extend([
        "",
        "## 5. Hiring Recommendations",
        "",
        f"- Suggested title: {recommendations.suggested_job_title}",
        f"- Suggested salary band: "
        f"{recommendations.salary_band or 'Insufficient comparable data'}",
        f"- Recommended skills: "
        f"{', '.join(recommendations.top_skills) or 'Insufficient evidence'}",
        f"- Rationale: {recommendations.rationale}",
        "",
        "## 6. Hiring Outlook",
        "",
        f"**{brief.hiring_outlook}**",
        "",
        brief.hiring_outlook_reason,
        "",
        "## 7. Run Notes",
        "",
        f"- Postings analysed: {notes.postings_analysed}",
        f"- Search retries: {notes.search_retries}",
        f"- Data source: {notes.data_source}",
        "",
        "### Questions Asked",
        "",
    ])

    if notes.questions_asked:
        for question in notes.questions_asked:
            lines.append(f"- {question}")
    else:
        lines.append("- No clarification required.")

    lines.extend([
        "",
        "### Answers Received",
        "",
    ])

    if notes.answers_received:
        for question, answer in notes.answers_received.items():
            lines.append(f"- {question}: {answer}")
    else:
        lines.append("- None.")

    lines.extend([
        "",
        "### Assumptions",
        "",
    ])

    if notes.assumptions:
        for assumption in notes.assumptions:
            lines.append(f"- {assumption}")
    else:
        lines.append("- No additional assumptions recorded.")

    lines.extend([
        "",
        "## 8. Limitations",
        "",
    ])

    for limitation in brief.limitations:
        lines.append(f"- {limitation}")

    return "\n".join(lines) + "\n"


def generate_market_brief(
    state: dict[str, Any],
) -> dict[str, Any]:
    """
    Analyse postings and generate JSON + Markdown briefs.

    Python calculates statistics.
    Gemini generates the narrative.
    Pydantic validates the complete report.
    """

    role = state.get("role", "Unknown")
    location = state.get("location", "Unknown")

    postings = state.get("postings", [])

    # 1. Calculate deterministic market statistics.
    metrics = compute_market_metrics(postings)

    unique_postings = metrics["deduplicated_postings"]

    # 2. Extract skills in small batches.
    if unique_postings:

        skill_result = extract_skills_from_postings(
            postings=unique_postings,
            model=build_skill_extraction_model(),
            batch_size=10,
        )

    else:

        skill_result = {
            "skills": [],
            "posting_skills": {},
            "postings_total": 0,
            "postings_with_extraction": 0,
            "extraction_coverage_percent": 0.0,
            "errors": [],
        }

    # 3. Build compact evidence for narrative generation.
    skill_by_posting = skill_result["posting_skills"]

    evidence = []

    for index, job in enumerate(unique_postings):

        posting_id = posting_identifier(job, index)

        evidence.append({
            "posting_id": posting_id,
            "title": job.get("title"),
            "company": job.get("company"),
            "location": job.get("location"),
            "extracted_skills": skill_by_posting.get(
                posting_id, []
            ),
        })

    narrative_payload = {
        "role": role,
        "location": location,
        "demand": metrics["demand"].model_dump(),
        "compensation": metrics["compensation"].model_dump(),
        "skills": [
            skill.model_dump()
            for skill in skill_result["skills"]
        ],
        "posting_evidence": evidence[:200],
    }

    # 4. Ask Gemini for interpretation only.
    narrative_errors = []

    narrative = None

    if unique_postings:

        model = get_gemini_model().with_structured_output(
            MarketNarrative,
            method="json_schema",
        )

        prompt = (
            "You are a talent market research analyst.\n\n"
            "Create a concise market interpretation based ONLY "
            "on the supplied evidence.\n\n"
            "Rules:\n"
            "1. Never invent job postings, counts, salaries or skills.\n"
            "2. Do not calculate or change numerical statistics.\n"
            "3. Do not provide a salary range unless comparable "
            "disclosed salary data supports one.\n"
            "4. Do not claim to know candidate supply, actual "
            "time-to-hire or fill rates from job postings alone.\n"
            "5. Treat hiring outlook as directional and explain "
            "the limitations.\n"
            "6. Keep the suggested title relevant to the requested role.\n"
            "7. Be explicit when the evidence is thin.\n\n"
            "EVIDENCE:\n"
            + json.dumps(
                narrative_payload,
                ensure_ascii=False,
                indent=2,
            )
        )

        # Retry once if structured output fails.
        for attempt in range(2):

            try:
                result = model.invoke(prompt)

                if isinstance(result, dict):
                    result = MarketNarrative.model_validate(result)

                elif not isinstance(result, MarketNarrative):
                    result = MarketNarrative.model_validate(
                        result.model_dump()
                    )

                narrative = result
                break

            except Exception as exc:
                narrative_errors.append(
                    f"Narrative attempt {attempt + 1} failed: "
                    f"{type(exc).__name__}: {exc}"
                )

    # 5. Safe fallback if no postings or both narrative attempts fail.
    if narrative is None:

        narrative = MarketNarrative(
            summary=(
                f"The search returned {len(unique_postings)} "
                f"unique postings for {role} in {location}. "
                "There is insufficient evidence for a confident "
                "market interpretation."
            ),
            suggested_job_title=role,
            recommendation_rationale=(
                "Retain the requested title until more evidence "
                "is available."
            ),
            hiring_outlook="Competitive",
            hiring_outlook_reason=(
                "A directional assessment is unavailable because "
                "the evidence is insufficient. Job postings alone "
                "do not establish candidate supply or hiring difficulty."
            ),
            limitations=[
                "The LLM narrative could not be generated reliably."
            ],
        )

    # 6. Build evidence-counted insights in Python.
    insights = build_evidence_insights(
        metrics,
        skill_result,
    )

    # 7. Create salary band only when evidence is adequate.
    compensation = metrics["compensation"]

    salary_band = format_salary_band(compensation)

    top_skills = [
        skill.skill
        for skill in skill_result["skills"][:5]
    ]

    recommendations = HiringRecommendation(
        suggested_job_title=narrative.suggested_job_title,
        salary_band=salary_band,
        top_skills=top_skills,
        rationale=narrative.recommendation_rationale,
    )

    # 8. Document limitations.
    limitations = [
        "Adzuna postings are an indexed sample, not a complete "
        "census of vacancies or available talent.",
        "Job descriptions may contain only short snippets; "
        "skill frequencies may therefore be undercounted.",
        "Job-posting volume does not directly measure candidate "
        "supply, hiring difficulty or time-to-fill.",
    ]
    

    postings_with_extraction = skill_result.get(
    "postings_with_extraction",
    0,
)

    postings_with_detected_skills = sum(
        1
        for skills in skill_by_posting.values()
        if skills
    )

    limitations.append(
        f"Structured skill extraction succeeded for "
        f"{postings_with_extraction} of {len(unique_postings)} "
        f"postings. {postings_with_detected_skills} postings "
        "contained at least one extracted skill. Empty extraction "
        "results do not prove that a job requires no skills."
    )
    

    if compensation.comparable_sample_size < 5:
        limitations.append(
            "Fewer than five comparable disclosed salary records "
            "were available. No recommended salary band is provided."
        )

    limitations.extend(narrative.limitations)

    errors = (
        list(state.get("errors", []))
        + skill_result["errors"]
        + narrative_errors
    )

    limitations.extend(
        f"Processing issue: {error}"
        for error in errors
    )

    limitations = list(dict.fromkeys(limitations))

    # 9. Assemble the validated Pydantic brief.
    brief = MarketBrief(
        role=role,
        location=location,

        summary=narrative.summary,

        demand=metrics["demand"],
        compensation=compensation,

        skills=skill_result["skills"],
        insights=insights,

        recommendations=recommendations,

        hiring_outlook=narrative.hiring_outlook,
        hiring_outlook_reason=(
            narrative.hiring_outlook_reason
            + " This assessment is directional because "
            "candidate supply data is unavailable."
        ),

        run_notes=RunNotes(
            questions_asked=state.get(
                "clarification_questions", []
            ),
            answers_received=state.get(
                "clarification_answers", {}
            ),
            search_retries=state.get("retry_count", 0),
            postings_analysed=len(unique_postings),
            assumptions=state.get("assumptions", []),
        ),

        limitations=limitations,
    )

    # 10. Serialize JSON and Markdown.
    analysis = {
    "demand": metrics["demand"].model_dump(mode="json"),
    "compensation": compensation.model_dump(mode="json"),

    "skill_extraction_coverage": skill_result[
        "extraction_coverage_percent"
    ],

    "postings_with_extraction": skill_result[
        "postings_with_extraction"
    ],

    "postings_with_detected_skills": sum(
        1
        for skills in skill_result["posting_skills"].values()
        if skills
    ),

    "posting_skill_evidence": skill_result[
        "posting_skills"
    ],
}

    return {
        "analysis": analysis,
        "market_brief": brief.model_dump(mode="json"),
        "markdown_brief": render_markdown(brief),
        "errors": errors,
    }
