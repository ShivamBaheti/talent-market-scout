from __future__ import annotations

from collections import Counter
from datetime import datetime, timezone
from typing import Any

from talent_scout.schemas.brief import (
    DemandMetrics,
    EmployerCount,
    CompensationMetrics,
)


VALID_SALARY_PERIODS = {
    "hour",
    "day",
    "week",
    "month",
    "year",
}


def deduplicate_postings(
    postings: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Remove repeated postings using ID, URL or fallback identity."""

    unique = []
    seen = set()

    for job in postings:

        job_id = job.get("id")
        url = job.get("url")

        identity = (
            str(job_id) if job_id
            else str(url) if url
            else (
                f"{job.get('title', '')}|"
                f"{job.get('company', '')}|"
                f"{job.get('location', '')}"
            ).casefold()
        )

        if identity in seen:
            continue

        seen.add(identity)
        unique.append(job)

    return unique


def parse_posting_date(value: str | None):
    """Parse an ISO-formatted posting date safely."""

    if not value:
        return None

    try:
        parsed = datetime.fromisoformat(
            value.replace("Z", "+00:00")
        )

        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=timezone.utc)

        return parsed

    except (ValueError, TypeError):
        return None


def calculate_quantile(
    values: list[float],
    percentile: float,
) -> float | None:
    """Calculate an interpolated quantile."""

    if not values:
        return None

    ordered = sorted(values)

    position = (len(ordered) - 1) * percentile

    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)

    fraction = position - lower

    result = (
        ordered[lower] * (1 - fraction)
        + ordered[upper] * fraction
    )

    return round(result, 2)



def compute_market_metrics(
    postings: list[dict[str, Any]],
    reference_date: datetime | None = None,
) -> dict[str, Any]:
    """
    Calculate demand and compensation metrics.

    All numerical statistics are derived from postings.
    Salary percentiles require consistent currency and period.
    """

    reference_date = reference_date or datetime.now(timezone.utc)

    if reference_date.tzinfo is None:
        reference_date = reference_date.replace(
            tzinfo=timezone.utc
        )

    # 1. Deduplicate postings.
    unique_postings = deduplicate_postings(postings)
    total = len(unique_postings)

    # 2. Calculate employer frequency and recent postings.
    employer_counter = Counter()
    recent_count = 0

    for job in unique_postings:
        company = (
            job.get("company") or "Unknown"
        ).strip()

        if company.casefold() != "unknown":
            employer_counter[company] += 1

        created = parse_posting_date(job.get("created_at"))

        if created:
            age_days = (
                reference_date - created
            ).total_seconds() / 86400

            if 0 <= age_days <= 30:
                recent_count += 1

    top_employers = [
        EmployerCount(
            employer=name,
            posting_count=count,
        )
        for name, count in employer_counter.most_common(5)
    ]

    demand = DemandMetrics(
        retrieved_postings=total,
        recent_postings_30d=recent_count,
        top_employers=top_employers,
    )

    # 3. Process compensation information.
    disclosed_count = 0
    predicted_count = 0

    disclosed_currencies = set()
    disclosed_periods = set()
    comparable_groups = set()
    comparable_salary_values = []

    for job in unique_postings:
        salary_min = job.get("salary_min")
        salary_max = job.get("salary_max")

        has_salary = (
            salary_min is not None
            or salary_max is not None
        )

        if not has_salary:
            continue

        predicted = job.get("salary_is_predicted")

        if predicted is True:
            predicted_count += 1
            continue

        if predicted is not False:
            # Unknown classification is not treated
            # as employer-disclosed compensation.
            continue

        disclosed_count += 1

        currency_value = job.get("salary_currency")
        period_value = job.get("salary_period")

        if currency_value:
            disclosed_currencies.add(currency_value)

        if period_value in VALID_SALARY_PERIODS:
            disclosed_periods.add(period_value)

        # Comparable statistics require both fields.
        if (
            not currency_value
            or period_value not in VALID_SALARY_PERIODS
        ):
            continue

        comparable_groups.add(
            (currency_value, period_value)
        )

        try:
            low = (
                float(salary_min)
                if salary_min is not None
                else None
            )

            high = (
                float(salary_max)
                if salary_max is not None
                else None
            )

        except (ValueError, TypeError):
            continue

        if (
            (low is not None and low <= 0)
            or (high is not None and high <= 0)
        ):
            continue

        if low is not None and high is not None:
            if low > high:
                continue

            midpoint = (low + high) / 2

        else:
            midpoint = low if low is not None else high

        comparable_salary_values.append(midpoint)

    # 4. Preserve known currency and period independently.
    currency = (
        next(iter(disclosed_currencies))
        if len(disclosed_currencies) == 1
        else None
    )

    period = (
        next(iter(disclosed_periods))
        if len(disclosed_periods) == 1
        else None
    )

    # 5. Calculate percentiles only for comparable records.
    minimum = None
    p25 = None
    median = None
    p75 = None
    maximum = None

    comparable_count = 0

    if (
        len(comparable_groups) == 1
        and comparable_salary_values
    ):
        currency, period = next(iter(comparable_groups))

        values = comparable_salary_values
        comparable_count = len(values)

        minimum = round(min(values), 2)
        p25 = calculate_quantile(values, 0.25)
        median = calculate_quantile(values, 0.50)
        p75 = calculate_quantile(values, 0.75)
        maximum = round(max(values), 2)

        note = (
            "Percentiles use posting-level salary midpoints "
            "or the single available bound. Only explicitly "
            "non-predicted salaries with matching currency "
            "and period are included."
        )

    elif len(comparable_groups) > 1:
        note = (
            "Salary records use mixed currencies or periods. "
            "Comparable percentiles were not calculated."
        )

    elif len(disclosed_currencies) > 1:
        note = (
            "Employer-disclosed salaries use multiple currencies. "
            "Comparable percentiles were not calculated."
        )

    elif len(disclosed_periods) > 1:
        note = (
            "Employer-disclosed salaries use multiple periods. "
            "Comparable percentiles were not calculated."
        )

    elif (
        len(disclosed_currencies) == 1
        and not disclosed_periods
    ):
        note = (
            f"Salary amounts were disclosed in {currency}, "
            "but their pay period was unavailable. "
            "Annual/monthly/hourly compensation cannot be "
            "established, so percentiles were not calculated."
        )

    else:
        note = (
            "Comparable salary statistics are unavailable. "
            "The available postings do not provide a verified "
            "salary period and currency combination."
        )

    # 6. Calculate disclosure share.
    disclosure_share = (
        disclosed_count / total * 100
        if total
        else 0.0
    )

    # 7. Build the validated compensation object.
    compensation = CompensationMetrics(
        currency=currency,
        period=period,
        employer_disclosed_postings=disclosed_count,
        predicted_salary_postings=predicted_count,
        disclosure_share_percent=round(disclosure_share, 2),
        comparable_sample_size=comparable_count,
        minimum=minimum,
        p25=p25,
        median=median,
        p75=p75,
        maximum=maximum,
        comparability_note=note,
    )

    # 8. IMPORTANT: Return at function indentation level.
    return {
        "posting_count": total,
        "demand": demand,
        "compensation": compensation,
        "deduplicated_postings": unique_postings,
    }
