
# Talent Market Scout Agent
### Technical Architecture and Design Notes

## 1. Architecture

The Talent Market Scout is implemented as a Python-based LangGraph StateGraph with a typed `TypedDict` state schema. It converts hiring requests into evidence-backed talent market briefs using Google Gemini and the Adzuna Jobs API.

The graph consists of intake, ambiguity assessment, clarification, search planning, job-search agent, tool execution, posting collection, search expansion and market analysis nodes.

Gemini is connected to the Adzuna search function through a LangChain `@tool` and LangGraph `ToolNode`. Conditional edges control both clarification routing and result sufficiency. Duplicate postings are removed before analysis.

Numerical demand and compensation metrics are calculated deterministically in Python. Gemini extracts skills and interprets the resulting evidence. Pydantic models validate the final market brief, which is exported as JSON and Markdown.

## 2. Human-in-the-Loop

Ambiguous requests trigger a genuine LangGraph interruption using `interrupt()`. The graph checkpoint is maintained using `MemorySaver`.

The user receives one to three targeted clarification questions. Their answers are submitted through `Command(resume=...)` using the same thread ID, allowing execution to continue from the interrupted node.

Clear requests skip this pause entirely.

Two sample executions demonstrate these behaviours: a clear Data Analyst request that proceeds directly, and an ambiguous Engineer request that pauses, receives clarification and resumes successfully.

## 3. Failure Modes and Limitations

- **Ambiguous requests:** Generic job titles and broad locations can produce irrelevant searches. Targeted clarification reduces this risk.
- **Insufficient postings:** The graph broadens job titles and date ranges, with a maximum of two retries.
- **API failures:** Timeouts, authorization failures, rate limits and malformed responses are handled through error reporting.
- **Incomplete salary data:** Missing salary disclosures and unknown pay periods prevent reliable compensation comparisons. Percentiles are only calculated from comparable records.
- **Skill extraction:** Job descriptions are often short snippets. Gemini can miss skills or extract overly broad terms. Normalization and per-posting deduplication reduce inconsistencies, but human review remains valuable.
- **Market interpretation:** Job postings do not reveal total candidate supply, application volume or actual time-to-hire. Hiring outlook is therefore directional rather than a measured prediction.
- **Checkpoint persistence:** MemorySaver provides in-memory checkpointing and does not preserve execution state across application restarts.

## 4. What's Next

With additional development time, I would introduce persistent checkpointing and long-term user preferences through LangGraph Store, build a lightweight interface for interactive clarification, and add more verified job data sources.

I would also improve skill taxonomy normalization, salary-period standardization, extraction evaluation and confidence calibration. For large datasets, parallel batch analysis using LangGraph's Send API would improve throughput.

The longer-term objective is to make the agent more reliable, explainable and useful for customer success teams preparing evidence-backed hiring recommendations.
