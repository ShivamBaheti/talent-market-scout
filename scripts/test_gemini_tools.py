import json

from langchain_core.messages import (
    HumanMessage,
    SystemMessage,
)

from talent_scout.agent.model import (
    get_model_with_job_tools,
)


def main():

    print("Initializing Gemini...")

    model = get_model_with_job_tools()

    messages = [
        SystemMessage(
            content=(
                "You are a talent market research assistant. "
                "You have access to a real jobs search tool. "
                "When asked to find job postings, use the "
                "search_adzuna_jobs tool. Never invent job listings."
            )
        ),
        HumanMessage(
            content=(
                "Find 10 recent Data Analyst job postings "
                "in Bangalore, India. "
                "Search within the last 30 days. "
                "Use the available jobs API tool."
            )
        ),
    ]

    print("Sending request to Gemini...\n")

    response = model.invoke(messages)

    print("Gemini response received.")

    print("\n--- Tool Calls ---")

    if not response.tool_calls:
        print("Gemini did not request a tool call.")
        print("Response:", response.content)
        return

    for tool_call in response.tool_calls:

        print("\nTool:", tool_call["name"])

        print(
            "Arguments:",
            json.dumps(
                tool_call["args"],
                indent=4,
            ),
        )

    print("\nSUCCESS: Gemini generated a tool call.")


if __name__ == "__main__":
    main()