import os
import re
from typing import Type

from crewai.tools import BaseTool
from google.adk.agents import Agent
from google.adk.integrations.crewai import CrewaiTool
from google.adk.models.lite_llm import LiteLlm
from pydantic import BaseModel, Field
from tavily import TavilyClient
from crewai_tools import ScrapeWebsiteTool


# --- Model ---------------------------------------------------------------
# Groq (LiteLLM "groq/" prefix). ADK loads GROQ_API_KEY from .env
groq_model = LiteLlm(
    model="groq/openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY"),
    # Groq's free tier allows 8000 tokens/minute; retry instead of failing.
    num_retries=5,
)

# Ollama (local) via LiteLLM. Use "ollama_chat/", not "ollama/".
ollama_model = LiteLlm(
    model=f"ollama_chat/{os.getenv('OLLAMA_MODEL', 'llama3.2')}",
    api_base=os.getenv("OLLAMA_API_BASE", "http://localhost:11434"),
)

# Pick the model with MODEL_PROVIDER (or LLM_PROVIDER) = groq|ollama in .env.
MODEL_PROVIDER = (
    os.getenv("MODEL_PROVIDER") or os.getenv("LLM_PROVIDER") or "groq"
).lower()
selected_model = ollama_model if MODEL_PROVIDER == "ollama" else groq_model

# Official Google pages that publish release notes and changelogs.
GOOGLE_RELEASE_NOTE_DOMAINS = [
    "cloud.google.com",
    "ai.google.dev",
    "developers.googleblog.com",
    "blog.google",
    "developer.android.com",
    "developer.chrome.com",
    "firebase.google.com",
    "workspaceupdates.googleblog.com",
    "support.google.com",
    "google.github.io",
    "github.com",
]

# Keep tool output small: everything returned is sent back to the model,
# and Groq's free tier caps tokens per minute.
MAX_PAGE_CHARS = 4000


# --- CrewAI tool 1: search Google release notes ----------------------------
class ReleaseNoteSearchInput(BaseModel):
    query: str = Field(
        ...,
        description=(
            "What to look for, e.g. 'Gemini API new models', "
            "'BigQuery release notes', 'Google ADK latest release'."
        ),
    )


class GoogleReleaseNoteSearchTool(BaseTool):
    name: str = "Google Release Note Search"
    description: str = (
        "Searches official Google sites for the newest release notes, "
        "changelogs and product announcements. Returns titles, URLs, "
        "publish dates and short snippets."
    )
    args_schema: Type[BaseModel] = ReleaseNoteSearchInput

    def _run(self, query: str) -> dict:
        api_key = os.getenv("TAVILY_API_KEY")
        if not api_key:
            return {"status": "error", "error_message": "TAVILY_API_KEY is not set."}
        try:
            response = TavilyClient(api_key=api_key).search(
                query=f"{query} release notes",
                topic="general",
                max_results=6,
                include_answer=True,
                include_domains=GOOGLE_RELEASE_NOTE_DOMAINS,
                time_range="month",
            )
            return {
                "status": "success",
                "answer": response.get("answer"),
                "results": [
                    {
                        "title": r.get("title"),
                        "url": r.get("url"),
                        "published_date": r.get("published_date"),
                        "snippet": (r.get("content") or "")[:500],
                    }
                    for r in response.get("results", [])
                ],
            }
        except Exception as e:
            return {"status": "error", "error_message": str(e)}


# --- CrewAI tool 2: scrape one release notes page (ScrapeWebsiteTool) ------
class GoogleReleaseNoteScrapeTool(ScrapeWebsiteTool):
    """CrewAI's ScrapeWebsiteTool, trimmed to the top of the page.

    ScrapeWebsiteTool returns the whole page text, which can be far more than
    Groq's free tier allows per minute. Release notes list the newest entries
    first, so keeping the start of the page keeps what matters.
    """

    name: str = "Google Release Note Scraper"
    description: str = (
        "Scrapes a Google release notes or changelog page with CrewAI's "
        "ScrapeWebsiteTool and returns the start of its text, where the "
        "newest entries are listed. Argument: website_url (full URL)."
    )

    def _run(self, **kwargs) -> dict:
        url = kwargs.get("website_url", self.website_url)
        try:
            text = super()._run(**kwargs)
            text = re.sub(r"\s+", " ", text).strip()
            return {"status": "success", "url": url, "text": text[:MAX_PAGE_CHARS]}
        except Exception as e:
            return {"status": "error", "url": url, "error_message": str(e)}


# CrewaiTool adapts each CrewAI tool into an ADK tool. ADK tool names cannot
# contain spaces, so give each one an explicit name.
release_note_search_tool = CrewaiTool(
    tool=GoogleReleaseNoteSearchTool(),
    name="search_google_release_notes",
    description=GoogleReleaseNoteSearchTool().description,
)

release_note_scrape_tool = CrewaiTool(
    tool=GoogleReleaseNoteScrapeTool(),
    name="scrape_release_note_page",
    description=GoogleReleaseNoteScrapeTool().description,
)

root_agent = Agent(
    name="Crew_AI_Tool_Agent",
    model=selected_model,
    description=(
        "An agent that reports the newest Google release notes using CrewAI tools."
    ),
    instruction=(
        "You are a Google release notes analyst. When the user asks what is new "
        "in a Google product (Gemini API, Google Cloud, BigQuery, Vertex AI, ADK, "
        "Android, Chrome, Firebase, Workspace and so on), call "
        "search_google_release_notes with a short query naming the product. "
        "If you need more detail, call scrape_release_note_page with "
        "website_url set to the most relevant official URL. Useful pages include "
        "https://ai.google.dev/gemini-api/docs/changelog , "
        "https://cloud.google.com/release-notes and "
        "https://github.com/google/adk-python/releases . "
        "Answer with the newest items first: for each, give the date, the "
        "product, what changed in one or two sentences, and the source URL. "
        "Only report what the tools returned. If nothing recent was found, "
        "say so instead of guessing."
    ),
    tools=[release_note_search_tool, release_note_scrape_tool],
)
