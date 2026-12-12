
# Talent Market Scout Agent

A human-in-the-loop AI agent that converts hiring requests into evidence-backed talent market briefs using real job postings.

Built with Python, LangGraph, LangChain, Google Gemini, Adzuna API and Pydantic.

## Features

- Hiring request intake and ambiguity detection.
- Human-in-the-loop clarification using LangGraph `interrupt()`.
- Graph resumption using `Command(resume=...)` and `MemorySaver`.
- Gemini-powered job search tool selection.
- Real job retrieval through the Adzuna API.
- Job posting deduplication.
- Conditional search expansion with a maximum of two retries.
- Demand and employer frequency analysis.
- Compensation disclosure and salary statistics.
- Gemini-based skill extraction and normalization.
- Pydantic-validated market briefs.
- JSON and Markdown report generation.
- Automated tests using Pytest.

## Architecture

The application is implemented as a LangGraph StateGraph with a typed state schema.

Main workflow:

1. Intake the hiring request.
2. Assess whether clarification is required.
3. Pause for human input when the request is ambiguous.
4. Create a job search plan.
5. Use Gemini tool calling to retrieve Adzuna postings.
6. Deduplicate job postings.
7. Evaluate result sufficiency and broaden the search up to two times.
8. Calculate market metrics and extract skills.
9. Generate a structured Pydantic market brief.
10. Export the result as JSON and Markdown.

## Technology Stack

| Component | Technology |
|---|---|
| Language | Python |
| Agent orchestration | LangGraph |
| LLM integration | LangChain |
| LLM provider | Google Gemini |
| Jobs data | Adzuna API |
| Tool calling | LangChain `@tool` and `ToolNode` |
| Structured output | Pydantic |
| Checkpointing | MemorySaver |
| Testing | Pytest |

## Project Structure

```text
talent-market-scout/
├── src/
│   └── talent_scout/
│       ├── agent/
│       ├── tools/
│       ├── schemas/
│       ├── analysis/
│       └── utils/
├── scripts/
├── tests/
├── samples/
│   ├── clear_request/
│   └── ambiguous_request/
├── README.md
├── writeup.md
├── requirements.txt
├── pyproject.toml
├── .env.example
└── .gitignore
```

## Setup

### 1. Clone the repository

    git clone https://github.com/ShivamBaheti/talent-market-scout.git
    cd talent-market-scout

### 2. Create a virtual environment

    python -m venv .venv

Activate on Windows:

    .venv\Scripts\Activate.ps1

### 3. Install dependencies

    python -m pip install -r requirements.txt
    python -m pip install -e .

### 4. Configure environment variables

Create a `.env` file using `.env.example` as a template.

Required configuration:

    GOOGLE_API_KEY=your_gemini_api_key
    GEMINI_MODEL=gemini-3.8-flash
    ADZUNA_APP_ID=your_adzuna_app_id
    ADZUNA_APP_KEY=your_adzuna_app_key
    ADZUNA_COUNTRY=in

Never commit `.env` or actual API credentials.

### 5. Run the clear-request example

    python scripts/run_agent.py

### 6. Run the ambiguous-request example

    python scripts/run_ambiguous_agent.py

### 7. Run automated tests

    pytest -v

## Sample Runs

Two completed sample runs are included.

### Clear Request

Input: `Data Analyst, Bangalore`

The agent identifies the request as sufficiently clear, skips clarification, retrieves real job postings and generates a market brief.

See `samples/clear_request/`.

### Ambiguous Request

Input: `Engineer, Karnataka`

The agent pauses and asks two clarification questions. After receiving the user's answers, it resumes the same graph execution and completes the market analysis.

See `samples/ambiguous_request/`.

## Market Analysis Methodology

- Demand and employer counts are calculated from retrieved postings.
- Duplicate postings are removed.
- Salary statistics use comparable disclosed salary records only.
- Missing salary periods are not assumed.
- Skill frequencies count normalized skills at most once per posting.
- Confidence tags are assigned using posting-count thresholds.
- Hiring outlook is directional and does not represent measured candidate supply or time-to-hire.

## Known Limitations

- Adzuna postings represent an indexed sample, not a complete vacancy census.
- Job descriptions may contain short snippets, limiting skill extraction.
- Salary information is frequently missing or lacks comparable pay periods.
- Candidate supply, application volume and actual time-to-fill cannot be inferred directly from job postings.
- MemorySaver provides in-memory checkpointing rather than persistent storage across application restarts.
- Skill extraction and narrative generation depend on LLM interpretation and may require human review.

## Security

- API credentials are stored locally in `.env`.
- `.env` is excluded through `.gitignore`.
- `.env.example` contains placeholders only.
- The confidential assessment PDF is not included in the repository.

## License

To be decided.

## Web Application

The project includes a Streamlit interface with two operating modes.

### Offline Demo Mode

The default mode replays the two recorded sample executions included in the repository.

- Clear hiring request demonstration.
- Ambiguous request and recorded clarification demonstration.
- Market brief visualisation.
- JSON and Markdown downloads.
- No external API requests or API credentials required.

Run locally:

    streamlit run app.py

### Live Research Mode

Live mode executes the LangGraph agent using Gemini and Adzuna.

Set `APP_MODE=live` and configure the required API credentials through environment variables or the hosting platform's secrets manager.

Live research depends on available API quotas and credentials.

### Deployment

The Streamlit application is deployed using Streamlit Community Cloud.

Entrypoint: `app.py`

Default deployment mode: `demo`
