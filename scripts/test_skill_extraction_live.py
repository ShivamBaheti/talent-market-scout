
import json

from talent_scout.tools.adzuna import fetch_adzuna_jobs

from talent_scout.analysis.skill_extraction import (
    build_skill_extraction_model,
    extract_skills_from_postings,
    posting_identifier,
)


def main():

    print("=" * 55)
    print("       LIVE SKILL EXTRACTION TEST")
    print("=" * 55)

    # Step 1: Fetch real postings
    print("\nFetching Adzuna job postings...")

    data = fetch_adzuna_jobs(
        query="Data Analyst",
        location="Bangalore",
        results_per_page=5,
        max_days_old=30,
        country_code="in",
    )

    postings = data["results"]

    if not postings:
        print("No postings returned.")
        return

    print("Postings fetched:", len(postings))

    # Step 2: Initialize structured-output model
    print("\nInitializing Gemini structured output...")

    model = build_skill_extraction_model()

    # Step 3: Extract skills
    print("\nExtracting skills using Gemini...")

    result = extract_skills_from_postings(
        postings=postings,
        model=model,
        batch_size=5,
    )

    # Step 4: Display individual posting results
    print("\n--- Skills by Job Posting ---")

    for index, job in enumerate(postings):

        posting_id = posting_identifier(job, index)

        skills = result["posting_skills"].get(
            posting_id,
            [],
        )

        print(f"\n{index + 1}. {job.get('title')}")
        print("   Company:", job.get("company"))
        print("   Skills:", ", ".join(skills) or "None extracted")

    # Step 5: Display aggregated results
    print("\n--- Aggregated Skill Frequencies ---")

    for item in result["skills"][:15]:

        print(
            f"{item.skill}: "
            f"{item.posting_count}/{result['postings_with_extraction']} "
            f"postings ({item.share_percent}%)"
        )

    # Step 6: Coverage
    print("\n--- Extraction Statistics ---")

    print("Total postings:", result["postings_total"])

    print(
        "Successfully processed:",
        result["postings_with_extraction"],
    )

    print(
        "Coverage:",
        result["extraction_coverage_percent"],
        "%",
    )

    if result["errors"]:
        print("\n--- Extraction Errors ---")

        for error in result["errors"]:
            print(error)

    # Step 7: Save the result locally for inspection
    output = {
        "postings_total": result["postings_total"],
        "postings_with_extraction": result[
            "postings_with_extraction"
        ],
        "extraction_coverage_percent": result[
            "extraction_coverage_percent"
        ],
        "skills": [
            item.model_dump()
            for item in result["skills"]
        ],
        "posting_skills": result["posting_skills"],
        "errors": result["errors"],
    }

    with open(
        "samples/skill_extraction_test.json",
        "w",
        encoding="utf-8",
    ) as file:

        json.dump(
            output,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\nResult saved to:")
    print("samples/skill_extraction_test.json")

    print("\nSKILL EXTRACTION TEST COMPLETED")


if __name__ == "__main__":
    main()
