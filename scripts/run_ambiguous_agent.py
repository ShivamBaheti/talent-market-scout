
import json
from pathlib import Path

from langgraph.types import Command

from talent_scout.agent.graph import build_graph


def save_json(path: Path, data: dict):
    path.write_text(
        json.dumps(
            data,
            indent=4,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )


def main():

    print("=" * 60)
    print("      AMBIGUOUS REQUEST — HUMAN-IN-THE-LOOP TEST")
    print("=" * 60)

    graph = build_graph()

    # The same thread ID MUST be used for pause and resume.
    config = {
        "configurable": {
            "thread_id": "ambiguous-karnataka-demo"
        },
        "recursion_limit": 20,
    }

    request = {
        "raw_request": "Engineer, Karnataka",
        "currency": "INR",
        "min_postings": 10,
    }

    print("\nInitial request:", request["raw_request"])

    # STEP 1: Execute until the clarification interrupt.
    print("\nRunning initial graph invocation...")

    paused_result = graph.invoke(request, config)

    pending_interrupts = paused_result.get(
        "__interrupt__", []
    )

    if not pending_interrupts:
        raise RuntimeError(
            "Expected a clarification interrupt, but none occurred."
        )

    interrupt_payload = pending_interrupts[0].value

    questions = interrupt_payload.get("questions", [])

    print("\n--- HUMAN-IN-THE-LOOP PAUSE ---")
    print("Graph successfully paused.")

    for index, question in enumerate(questions, start=1):
        print(f"{index}. {question}")

    # STEP 2: Simulate a human response.
    answers = {
        "role": "Software Engineer",
        "location": "Bengaluru",
    }

    print("\n--- HUMAN ANSWERS ---")
    print(json.dumps(answers, indent=4))

    # STEP 3: Resume the same graph and same thread.
    print("\nResuming the original graph...")

    final_result = graph.invoke(
        Command(resume=answers),
        config,
    )

    if final_result.get("__interrupt__"):
        raise RuntimeError(
            "The graph paused again unexpectedly."
        )

    brief = final_result.get("market_brief")
    markdown = final_result.get("markdown_brief")

    if not brief or not markdown:
        raise RuntimeError(
            "The final market brief was not generated."
        )

    # STEP 4: Save the completed assessment sample.
    output_dir = Path("samples/ambiguous_request")
    output_dir.mkdir(parents=True, exist_ok=True)

    save_json(
        output_dir / "input.json",
        request,
    )

    save_json(
        output_dir / "answers.json",
        answers,
    )

    save_json(
        output_dir / "brief.json",
        brief,
    )

    save_json(
        output_dir / "postings.json",
        final_result.get("postings", []),
    )

    save_json(
        output_dir / "analysis.json",
        final_result.get("analysis", {}),
    )

    questions_text = "\n".join(
        f"{index}. {question}"
        for index, question in enumerate(
            questions,
            start=1,
        )
    )

    (output_dir / "questions.md").write_text(
        "# Clarification Questions\n\n"
        + questions_text
        + "\n",
        encoding="utf-8",
    )

    (output_dir / "brief.md").write_text(
        markdown,
        encoding="utf-8",
    )

    # STEP 5: Display final results.
    print("\n" + "=" * 60)
    print("          AMBIGUOUS REQUEST COMPLETED")
    print("=" * 60)

    print("Original request:", request["raw_request"])
    print("Final role:", final_result.get("role"))
    print("Final location:", final_result.get("location"))

    print(
        "Clarification questions:",
        len(questions),
    )

    print(
        "Postings retrieved:",
        len(final_result.get("postings", [])),
    )

    print(
        "Search retries:",
        final_result.get("retry_count", 0),
    )

    print(
        "Hiring outlook:",
        brief.get("hiring_outlook"),
    )

    print("\nSaved files:")

    for file in sorted(output_dir.iterdir()):
        print("-", file)

    print("\nSUCCESS: Human-in-the-loop workflow completed.")


if __name__ == "__main__":
    main()
