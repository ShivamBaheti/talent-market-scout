import os

from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

from talent_scout.tools.adzuna import search_adzuna_jobs


load_dotenv()


def get_gemini_model():
    """Initialize the Gemini chat model."""

    api_key = os.getenv("GOOGLE_API_KEY")

    if not api_key:
        raise ValueError("GOOGLE_API_KEY is not configured.")

    model_name = os.getenv(
        "GEMINI_MODEL",
        "gemini-3.8-flash",
    )

    return ChatGoogleGenerativeAI(
        model=model_name,
        google_api_key=api_key,
    )


def get_model_with_job_tools():
    """
    Bind the Adzuna jobs search tool to Gemini.

    Gemini can now decide when to call the jobs API.
    """

    model = get_gemini_model()

    model_with_tools = model.bind_tools(
        [search_adzuna_jobs]
    )

    return model_with_tools