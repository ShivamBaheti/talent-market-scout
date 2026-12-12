from __future__ import annotations

import json
import os
from typing import Any

import requests
from dotenv import load_dotenv
from langchain_core.tools import tool


load_dotenv()

BASE_URL = "https://api.adzuna.com/v1/api"

SUPPORTED_COUNTRIES = {
    "gb", "us", "at", "au", "be", "br",
    "ca", "ch", "de", "es", "fr", "in",
    "it", "mx", "nl", "nz", "pl", "sg", "za",
}

COUNTRY_CURRENCIES = {
    "in": "INR",
    "gb": "GBP",
    "us": "USD",
    "au": "AUD",
    "ca": "CAD",
    "sg": "SGD",
    "nz": "NZD",
    "za": "ZAR",
    "br": "BRL",
    "pl": "PLN",
    "ch": "CHF",
    "de": "EUR",
    "fr": "EUR",
    "es": "EUR",
    "it": "EUR",
    "nl": "EUR",
    "at": "EUR",
    "be": "EUR",
}


class AdzunaAPIError(Exception):
    """Raised when the Adzuna API request fails."""


def _to_number(value: Any) -> float | None:
    """Safely convert salary values into numbers."""

    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def normalize_job(
    job: dict[str, Any],
    country_code: str,
) -> dict[str, Any]:
    """Convert an Adzuna posting into our standard format."""

    company = job.get("company") or {}
    location = job.get("location") or {}

    salary_min = _to_number(job.get("salary_min"))
    salary_max = _to_number(job.get("salary_max"))

    predicted = job.get("salary_is_predicted")

    if predicted is not None:
        predicted = str(predicted) == "1"

    currency = (
        COUNTRY_CURRENCIES.get(country_code)
        if salary_min is not None or salary_max is not None
        else None
    )

    return {
        "id": str(job.get("id", "")),
        "title": job.get("title", ""),
        "company": company.get("display_name", "Unknown"),
        "location": location.get("display_name", "Unknown"),
        "description": job.get("description", ""),

        "salary_min": salary_min,
        "salary_max": salary_max,
        "salary_currency": currency,

        # Do not invent an annual/monthly/hourly period.
        "salary_period": job.get("salary_period"),

        "salary_is_predicted": predicted,

        "created_at": job.get("created"),
        "url": job.get("redirect_url", ""),
        "source": "Adzuna",
    }


def fetch_adzuna_jobs(
    query: str,
    location: str,
    results_per_page: int = 20,
    page: int = 1,
    max_days_old: int = 30,
    country_code: str | None = None,
) -> dict[str, Any]:
    """Fetch and normalize job postings from Adzuna."""

    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")

    if not app_id or not app_key:
        raise AdzunaAPIError(
            "Adzuna credentials are missing from environment variables."
        )

    country_code = (
        country_code or os.getenv("ADZUNA_COUNTRY", "in")
    ).strip().lower()

    if country_code not in SUPPORTED_COUNTRIES:
        raise AdzunaAPIError(
            f"Unsupported Adzuna country code: {country_code}"
        )

    if not query.strip():
        raise AdzunaAPIError("Search query cannot be empty.")

    if not location.strip():
        raise AdzunaAPIError("Search location cannot be empty.")

    results_per_page = max(1, min(results_per_page, 50))
    page = max(1, page)
    max_days_old = max(1, max_days_old)

    url = (
        f"{BASE_URL}/jobs/{country_code}/search/{page}"
    )

    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": results_per_page,
        "what": query,
        "where": location,
        "max_days_old": max_days_old,
        "content-type": "application/json",
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers={"Accept": "application/json"},
            timeout=(5, 25),
        )

    except requests.Timeout as exc:
        raise AdzunaAPIError(
            "Adzuna API request timed out."
        ) from exc

    except requests.RequestException as exc:
        raise AdzunaAPIError(
            "Could not connect to Adzuna API."
        ) from exc

    if response.status_code in (401, 403, 410):
        raise AdzunaAPIError(
            "Adzuna authorization failed. Check your API credentials."
        )

    if response.status_code == 429:
        raise AdzunaAPIError(
            "Adzuna rate limit reached. Retry later."
        )

    if response.status_code >= 500:
        raise AdzunaAPIError(
            f"Adzuna server error: HTTP {response.status_code}"
        )

    if not response.ok:
        raise AdzunaAPIError(
            f"Adzuna returned HTTP {response.status_code}."
        )

    try:
        data = response.json()

    except ValueError as exc:
        raise AdzunaAPIError(
            "Adzuna returned an invalid JSON response."
        ) from exc

    if not isinstance(data, dict):
        raise AdzunaAPIError(
            "Unexpected response format from Adzuna."
        )

    if data.get("exception"):
        raise AdzunaAPIError(
            str(data.get("display") or data["exception"])
        )

    results = data.get("results", [])

    if not isinstance(results, list):
        raise AdzunaAPIError(
            "Unexpected job results format."
        )

    normalized = [
        normalize_job(job, country_code)
        for job in results
        if isinstance(job, dict)
    ]

    return {
        "source": "Adzuna API",
        "country_code": country_code,
        "query": query,
        "location": location,
        "page": page,
        "results_count": len(normalized),
        "total_available": data.get("count"),
        "results": normalized,
    }


@tool
def search_adzuna_jobs(
    query: str,
    location: str,
    results_per_page: int = 20,
    page: int = 1,
    max_days_old: int = 30,
    country_code: str | None = None,
) -> str:
    """
    Search real job postings using the Adzuna API.

    Use this tool to find jobs by role and location.

    Returns normalized job information including title,
    employer, location, salary, description and job URL.
    """

    try:
        result = fetch_adzuna_jobs(
            query=query,
            location=location,
            results_per_page=results_per_page,
            page=page,
            max_days_old=max_days_old,
            country_code=country_code,
        )

        return json.dumps(result, ensure_ascii=False)

    except AdzunaAPIError as exc:
        return json.dumps({
            "error": str(exc)
        })