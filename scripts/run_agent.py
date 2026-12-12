import json
from pathlib import Path

from talent_scout.agent.graph import build_graph


def save_json(path: Path, data: dict):
    path.write_text(
        json.dumps(data, indent=4, ensure_ascii=False),
        encoding="utf-8",
    )


def main():

    print("=" * 60)
    print("         TALENT MARKET SCOUT AGENT")
    print("=" * 60)

    graph = build_graph()

    config = {
        "configurable": {
            "thread_id": "first-live-agent-run"
        },
        "recursion_limit": 20,
    }

    request = {
        "raw_request": "Data Analyst, Bangalore",
        "currency": "INR",
        "min_postings": 10,
    }

    print("\nRequest:", request["raw_request"])
    print("\nExecuting complete agent workflow...\n")

    try:
        result = graph.invoke(request, config)

    except Exception as exc:
        print("\nAGENT EXECUTION FAILED")
        print(type(exc).__name__, str(exc))
        raise

    postings = result.get("postings", [])
    brief = result.get("market_brief")
    markdown = result.get("markdown_brief")

    if not brief or not markdown:
        raise RuntimeError(
            "The agent completed without generating both briefs."
        )

    # Save assessment sample.
    output_dir = Path("samples/clear_request")
    output_dir.mkdir(parents=True, exist_ok=True)

    save_json(
        output_dir / "input.json",
        request,
    )

    save_json(
        output_dir / "brief.json",
        brief,
    )

    (output_dir / "brief.md").write_text(
        markdown,
        encoding="utf-8",
    )

    questions = result.get(
        "clarification_questions", []
    )

    questions_text = (
        "\n".join(f"- {q}" for q in questions)
        if questions
        else "No clarification questions were asked."
    )

    (output_dir / "questions.md").write_text(
        "# Clarification Questions\n\n" + questions_text,
        encoding="utf-8",
    )

    print("\n" + "=" * 60)
    print("             FINAL RESULTS")
    print("=" * 60)

    print("Role:", result.get("role"))
    print("Location:", result.get("location"))
    print("Postings retrieved:", len(postings))
    print("Retries:", result.get("retry_count", 0))

    print(
        "Skills identified:",
        len(brief.get("skills", [])),
    )

    print(
        "Hiring outlook:",
        brief.get("hiring_outlook"),
    )

    print(
        "Salary median:",
        brief.get("compensation", {}).get("median"),
    )

    print("\n--- Generated Files ---")
    print(output_dir / "input.json")
    print(output_dir / "brief.json")
    print(output_dir / "brief.md")
    print(output_dir / "questions.md")

    print("\nCOMPLETE AGENT EXECUTION SUCCESSFUL")


if __name__ == "__main__":
    main()