
from typing import Literal

from pydantic import BaseModel, Field


ConfidenceTag = Literal["High", "Medium", "Low"]

HiringOutlook = Literal[
    "Favourable",
    "Competitive",
    "Hard to fill",
]

SalaryPeriod = Literal[
    "hour",
    "day",
    "week",
    "month",
    "year",
]


class EmployerCount(BaseModel):
    employer: str
    posting_count: int = Field(ge=0)


class SkillFrequency(BaseModel):
    skill: str
    posting_count: int = Field(ge=0)
    share_percent: float = Field(ge=0, le=100)


class DemandMetrics(BaseModel):
    retrieved_postings: int = Field(ge=0)
    recent_postings_30d: int = Field(ge=0)
    top_employers: list[EmployerCount] = Field(default_factory=list)


class CompensationMetrics(BaseModel):
    currency: str | None = None
    period: SalaryPeriod | None = None

    employer_disclosed_postings: int = Field(ge=0)
    predicted_salary_postings: int = Field(ge=0)

    disclosure_share_percent: float = Field(
        ge=0,
        le=100,
    )

    comparable_sample_size: int = Field(ge=0)

    minimum: float | None = None
    p25: float | None = None
    median: float | None = None
    p75: float | None = None
    maximum: float | None = None

    comparability_note: str = ""


class MarketInsight(BaseModel):
    finding: str
    confidence: ConfidenceTag
    postings_count: int = Field(ge=0)
    caveat: str | None = None


class HiringRecommendation(BaseModel):
    suggested_job_title: str
    salary_band: str | None = None
    top_skills: list[str] = Field(default_factory=list)
    rationale: str


class RunNotes(BaseModel):
    questions_asked: list[str] = Field(default_factory=list)
    answers_received: dict[str, str] = Field(default_factory=dict)

    search_retries: int = Field(ge=0, le=2)
    postings_analysed: int = Field(ge=0)

    assumptions: list[str] = Field(default_factory=list)
    data_source: str = "Adzuna API"


class MarketBrief(BaseModel):
    role: str
    location: str

    summary: str

    demand: DemandMetrics
    compensation: CompensationMetrics

    skills: list[SkillFrequency] = Field(default_factory=list)

    insights: list[MarketInsight] = Field(default_factory=list)

    recommendations: HiringRecommendation

    hiring_outlook: HiringOutlook
    hiring_outlook_reason: str

    run_notes: RunNotes

    limitations: list[str] = Field(default_factory=list)

class PostingSkillExtraction(BaseModel):
    """Skills extracted from one job posting."""

    posting_id: str
    skills: list[str] = Field(default_factory=list)


class SkillExtractionBatch(BaseModel):
    """Structured skill extraction for multiple postings."""

    postings: list[PostingSkillExtraction] = Field(
        default_factory=list
    )
class MarketNarrative(BaseModel):
    """LLM-generated interpretation of calculated market data."""

    summary: str

    suggested_job_title: str

    recommendation_rationale: str

    hiring_outlook: HiringOutlook

    hiring_outlook_reason: str

    limitations: list[str] = Field(
        default_factory=list
    )