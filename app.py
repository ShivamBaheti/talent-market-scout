
from __future__ import annotations

import json
import os
import sys
import uuid
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv


# ==================================================
# 1. APPLICATION CONFIGURATION
# ==================================================

ROOT = Path(__file__).resolve().parent

sys.path.insert(0, str(ROOT / "src"))

st.set_page_config(
    page_title="Talent Market Scout",
    page_icon="🔎",
    layout="wide",
)

load_dotenv()


def get_setting(name: str, default=None):
    """Read Streamlit Cloud secrets or local environment variables."""

    try:
        value = st.secrets.get(name)
    except Exception:
        value = None

    if value is None:
        value = os.getenv(name, default)

    return value if value is not None else default


# Populate environment variables from Streamlit Cloud secrets.
for key in [
    "GOOGLE_API_KEY",
    "GEMINI_MODEL",
    "ADZUNA_APP_ID",
    "ADZUNA_APP_KEY",
    "ADZUNA_COUNTRY",
]:
    value = get_setting(key)
    if value:
        os.environ[key] = str(value)


# Default to demo mode. Live mode must be explicitly enabled.
APP_MODE = str(
    get_setting("APP_MODE", "demo")
).strip().lower()


# ==================================================
# 2. SAMPLE DATA LOADER
# ==================================================

def load_sample(sample_name: str) -> dict:
    """Load an existing completed sample run from the repository."""

    folder = ROOT / "samples" / sample_name

    required_files = [
        "input.json",
        "brief.json",
        "brief.md",
    ]

    for filename in required_files:
        if not (folder / filename).exists():
            raise FileNotFoundError(
                f"Missing sample file: {filename}"
            )

    def read_json(filename):
        path = folder / filename

        if not path.exists():
            return {}

        return json.loads(
            path.read_text(encoding="utf-8")
        )

    def read_text(filename):
        path = folder / filename

        if not path.exists():
            return ""

        return path.read_text(encoding="utf-8")

    return {
        "input": read_json("input.json"),
        "brief": read_json("brief.json"),
        "answers": read_json("answers.json"),
        "analysis": read_json("analysis.json"),
        "postings": read_json("postings.json"),
        "markdown": read_text("brief.md"),
        "questions": read_text("questions.md"),
    }


# ==================================================
# 3. COMMON MARKET BRIEF DISPLAY
# ==================================================

def render_market_brief(
    brief: dict,
    markdown: str,
    postings: list | None = None,
    analysis: dict | None = None,
):
    """Display a completed market brief and its evidence."""

    demand = brief.get("demand", {})
    compensation = brief.get("compensation", {})
    recommendations = brief.get("recommendations", {})

    st.success("Market brief loaded successfully.")

    st.subheader(
        f"{brief.get('role', 'Unknown')} — "
        f"{brief.get('location', 'Unknown')}"
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            "Job postings",
            demand.get("retrieved_postings", 0),
        )

    with col2:
        st.metric(
            "Salary disclosure",
            f"{compensation.get('disclosure_share_percent', 0)}%",
        )

    with col3:
        st.metric(
            "Hiring outlook",
            brief.get("hiring_outlook", "Unavailable"),
        )

    st.markdown("### Executive Summary")
    st.write(brief.get("summary", ""))

    tabs = st.tabs([
        "Market Brief",
        "Skills & Employers",
        "Supporting Evidence",
        "Structured JSON",
    ])

    with tabs[0]:
        st.markdown(markdown)

    with tabs[1]:
        st.markdown("#### Most-requested skills")

        skills = brief.get("skills", [])

        if skills:
            st.dataframe(
                [
                    {
                        "Skill": item["skill"],
                        "Postings": item["posting_count"],
                        "Share (%)": item["share_percent"],
                    }
                    for item in skills[:20]
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No skills available.")

        st.markdown("#### Top employers")

        employers = demand.get("top_employers", [])

        if employers:
            st.dataframe(
                [
                    {
                        "Employer": item["employer"],
                        "Postings": item["posting_count"],
                    }
                    for item in employers
                ],
                use_container_width=True,
                hide_index=True,
            )

        st.markdown("#### Hiring recommendation")
        st.write(
            recommendations.get("rationale", "")
        )

    with tabs[2]:
        if analysis:
            st.markdown("#### Calculated analysis")
            st.json(analysis)

        if postings:
            st.markdown("#### Retrieved job postings")

            st.dataframe(
                [
                    {
                        "Title": job.get("title"),
                        "Company": job.get("company"),
                        "Location": job.get("location"),
                        "Salary minimum": job.get("salary_min"),
                        "Salary maximum": job.get("salary_max"),
                        "Source": job.get("source"),
                        "URL": job.get("url"),
                    }
                    for job in postings
                ],
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info(
                "Raw posting records are not included "
                "in this sample folder."
            )

    with tabs[3]:
        st.json(brief)

    st.divider()

    col1, col2, col3 = st.columns(3)

    with col1:
        st.download_button(
            "Download JSON",
            data=json.dumps(
                brief,
                indent=4,
                ensure_ascii=False,
            ),
            file_name="talent_market_brief.json",
            mime="application/json",
            use_container_width=True,
        )

    with col2:
        st.download_button(
            "Download Markdown",
            data=markdown,
            file_name="talent_market_brief.md",
            mime="text/markdown",
            use_container_width=True,
        )

    with col3:
        st.download_button(
            "Download postings",
            data=json.dumps(
                postings or [],
                indent=4,
                ensure_ascii=False,
            ),
            file_name="job_postings.json",
            mime="application/json",
            use_container_width=True,
        )


# ==================================================
# 4. OFFLINE DEMO MODE
# ==================================================

def render_demo_mode():
    """Replay saved examples without external API requests."""

    st.title("🔎 Talent Market Scout")

    st.markdown(
        """
        ### AI-powered talent market intelligence

        Explore how the agent transforms hiring requests
        into structured, evidence-backed market briefs.
        """
    )

    st.warning(
        "OFFLINE DEMO MODE — This application replays "
        "previously completed sample runs. It does not make "
        "fresh Gemini or Adzuna API requests."
    )

    st.markdown("### Choose a recorded scenario")

    scenario = st.radio(
        "Sample run",
        [
            "Clear request — Data Analyst, Bangalore",
            "Ambiguous request — Engineer, Karnataka",
        ],
        horizontal=False,
    )

    sample_name = (
        "clear_request"
        if scenario.startswith("Clear")
        else "ambiguous_request"
    )

    st.caption(
        "Both scenarios use real outputs previously generated "
        "by the LangGraph agent."
    )

    if st.button(
        "Replay recorded run",
        type="primary",
        use_container_width=True,
    ):
        try:
            st.session_state["demo_sample"] = load_sample(
                sample_name
            )
            st.session_state["demo_sample_name"] = sample_name

        except Exception as exc:
            st.error(
                f"Could not load saved sample: "
                f"{type(exc).__name__}"
            )

    sample = st.session_state.get("demo_sample")
    active_sample_name = st.session_state.get(
    "demo_sample_name",
    sample_name,
    )

    if not sample:
        st.info(
            "Select a scenario and click Replay recorded run "
            "to explore the agent's output."
        )
        return

    st.divider()

    st.markdown("## Recorded execution")

    raw_request = sample["input"].get(
        "raw_request",
        "Unknown request",
    )

    st.markdown(f"**Original hiring request:** `{raw_request}`")

    if active_sample_name == "ambiguous_request":
        st.markdown("### 1. Clarification pause")

        st.write(
            "The recorded agent execution identified ambiguity "
            "and paused using LangGraph's interrupt() mechanism."
        )

        st.markdown(sample["questions"])

        st.markdown("### 2. Recorded human answers")

        if sample["answers"]:
            st.json(sample["answers"])

        st.write(
            "In this completed run, the original LangGraph "
            "execution resumed with Command(resume=...) using "
            "the same thread ID."
        )

        st.info(
            "This is a replay of the recorded successful "
            "interrupt/resume run, not a new graph execution."
        )

    else:
        st.markdown("### Direct execution")

        st.success(
            "This recorded request was sufficiently clear. "
            "The agent skipped clarification and proceeded "
            "directly to search planning."
        )

        st.markdown(sample["questions"])

    st.divider()

    st.markdown("## Final market intelligence report")

    render_market_brief(
        brief=sample["brief"],
        markdown=sample["markdown"],
        postings=sample["postings"],
        analysis=sample["analysis"],
    )


# ==================================================
# 5. LIVE RESEARCH MODE
# ==================================================

def render_live_mode():
    """Execute the real LangGraph agent using configured API keys."""

    required_keys = [
        "GOOGLE_API_KEY",
        "ADZUNA_APP_ID",
        "ADZUNA_APP_KEY",
    ]

    missing = [
        key for key in required_keys
        if not os.getenv(key)
    ]

    if missing:
        st.error(
            "Live mode requires configured API credentials. "
            "Add them to the application's secrets settings."
        )
        return

    from langgraph.types import Command

    @st.cache_resource(show_spinner=False)
    def get_graph():
        from talent_scout.agent.graph import build_graph
        return build_graph()

    defaults = {
        "live_status": "idle",
        "live_config": None,
        "live_payload": None,
        "live_result": None,
        "live_error": None,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value

    def process_result(result):
        interrupts = result.get("__interrupt__", [])

        if interrupts:
            st.session_state.live_payload = interrupts[0].value
            st.session_state.live_status = "awaiting_clarification"

        elif (
            result.get("market_brief")
            and result.get("markdown_brief")
        ):
            st.session_state.live_result = result
            st.session_state.live_status = "completed"

        else:
            raise RuntimeError(
                "The graph did not return a completed market brief."
            )

    st.title("🔎 Talent Market Scout")

    st.markdown(
        "### Live talent market research"
    )

    st.success(
        "LIVE RESEARCH MODE — New requests use Gemini "
        "and the Adzuna Jobs API."
    )

    if st.session_state.live_status in ("idle", "error"):

        if st.session_state.live_error:
            st.error(st.session_state.live_error)

        with st.form("live_request_form"):

            request = st.text_input(
                "Hiring request",
                placeholder="Data Analyst, Bangalore",
            )

            currency = st.selectbox(
                "Preferred salary currency",
                ["INR", "USD", "GBP", "EUR", "AUD", "CAD"],
            )

            minimum = st.slider(
                "Minimum target postings",
                5, 50, 10,
            )

            acknowledged = st.checkbox(
                "I understand that this request makes live API calls."
            )

            submitted = st.form_submit_button(
                "Research Talent Market",
                type="primary",
                use_container_width=True,
            )

        if submitted:

            if not request.strip() or not acknowledged:
                st.warning(
                    "Enter a request and acknowledge API usage."
                )

            else:

                config = {
                    "configurable": {
                        "thread_id": uuid.uuid4().hex,
                    },
                    "recursion_limit": 20,
                }

                st.session_state.live_config = config

                try:
                    with st.spinner("Researching the market..."):
                        result = get_graph().invoke(
                            {
                                "raw_request": request.strip(),
                                "currency": currency,
                                "min_postings": minimum,
                            },
                            config,
                        )

                    process_result(result)

                except Exception as exc:
                    st.session_state.live_error = (
                        f"{type(exc).__name__}. "
                        "Check the application logs."
                    )
                    st.session_state.live_status = "error"

                st.rerun()

    elif st.session_state.live_status == "awaiting_clarification":

        payload = st.session_state.live_payload or {}

        st.subheader("Clarification needed")

        questions = payload.get("questions", [])

        for index, question in enumerate(questions, start=1):
            st.markdown(f"**{index}. {question}**")

        question_text = " ".join(questions).casefold()

        needs_role = any(
            term in question_text
            for term in ["type of", "job role", "specific role"]
        )

        needs_location = any(
            term in question_text
            for term in ["city", "location", "region", "state", "country"]
        )

        with st.form("live_clarification_form"):

            answers = {}

            if needs_role:
                answers["role"] = st.text_input(
                    "Specific job role",
                    placeholder="Software Engineer",
                )

            if needs_location:
                answers["location"] = st.text_input(
                    "Specific location",
                    placeholder="Bengaluru",
                )

            submitted = st.form_submit_button(
                "Submit answers and resume agent",
                type="primary",
                use_container_width=True,
            )

        if submitted:

            if any(not value.strip() for value in answers.values()):
                st.warning("Please complete the clarification fields.")

            else:
                try:
                    with st.spinner("Resuming agent..."):
                        result = get_graph().invoke(
                            Command(resume=answers),
                            st.session_state.live_config,
                        )

                    process_result(result)

                except Exception as exc:
                    st.session_state.live_error = (
                        f"{type(exc).__name__}. "
                        "Check application logs."
                    )
                    st.session_state.live_status = "error"

                st.rerun()

    elif st.session_state.live_status == "completed":

        result = st.session_state.live_result

        render_market_brief(
            result["market_brief"],
            result["markdown_brief"],
            result.get("postings", []),
            result.get("analysis", {}),
        )

        if st.button("Start another research request"):
            for key in defaults:
                st.session_state.pop(key, None)
            st.rerun()


# ==================================================
# 6. SIDEBAR AND MODE ROUTING
# ==================================================

with st.sidebar:
    st.title("Talent Market Scout")

    st.markdown("**Application mode**")

    if APP_MODE == "demo":
        st.success("Offline Demo")
        st.caption(
            "Uses recorded sample runs. No external API calls."
        )

    elif APP_MODE == "live":
        st.warning("Live Research")
        st.caption(
            "Uses Gemini and Adzuna API credentials."
        )

    else:
        st.error("Invalid APP_MODE setting.")


if APP_MODE == "demo":
    render_demo_mode()

elif APP_MODE == "live":
    render_live_mode()

else:
    st.error(
        "APP_MODE must be either 'demo' or 'live'."
    )
