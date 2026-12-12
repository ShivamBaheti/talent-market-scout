import json

from talent_scout.tools.adzuna import search_adzuna_jobs


def main():
    print("Searching Adzuna for Data Analyst jobs in Bangalore...\n")

    result = search_adzuna_jobs.invoke({
        "query": "Data Analyst",
        "location": "Bangalore",
        "results_per_page": 10,
        "page": 1,
        "max_days_old": 30,
        "country_code": "in",
    })

    data = json.loads(result)

    if "error" in data:
        print("API ERROR:", data["error"])
        return

    print("API CONNECTION SUCCESSFUL")
    print("Source:", data["source"])
    print("Country:", data["country_code"])
    print("Results retrieved:", data["results_count"])
    print("Total available:", data["total_available"])

    print("\n--- Sample Job Postings ---")

    for job in data["results"][:5]:
        print("\nTitle:", job["title"])
        print("Company:", job["company"])
        print("Location:", job["location"])
        print("Salary:", job["salary_min"], "-", job["salary_max"])
        print("Currency:", job["salary_currency"])
        print("Predicted:", job["salary_is_predicted"])
        print("URL:", job["url"])


if __name__ == "__main__":
    main()
