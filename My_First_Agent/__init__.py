import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from tavily import TavilyClient


def morning_greet(name:str)->str:
    return f"Good Morning,{name}! How Can I Assists You Today? My Mood Is Amazing"

def evening_greet(name:str)->str:
    return f"Good Evening,{name}! How Can I Assists You Today? My Mood Is Amazing"

def web_search(query: str) -> dict:
    """Searches the web with Tavily for up-to-date information.

    Args:
        query: The search query.

    Returns:
        A dict with a short answer and a list of results, each having a
        title, url and snippet.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return {"status": "error", "error_message": "TAVILY_API_KEY is not set."}
    try:
        response = TavilyClient(api_key=api_key).search(
            query=query,
            max_results=5,
            include_answer=True,
        )
        return {
            "status": "success",
            "answer": response.get("answer"),
            "results": [
                {"title": r.get("title"), "url": r.get("url"), "snippet": r.get("content")}
                for r in response.get("results", [])
            ],
        }
    except Exception as e:
        return {"status": "error", "error_message": str(e)}


# Groq via LiteLLM. GROQ_API_KEY is loaded from .env and read automatically.
# Note: ADK's built-in `google_search` tool only works with Gemini models,
# so a plain function tool backed by Tavily is used for web search instead.
# TAVILY_API_KEY is loaded from .env as well.

root_agent = Agent(
    name="My_First_Agent",
    model=LiteLlm(model="groq/openai/gpt-oss-20b"),
    description="An example agent that answers user queries.",
    instruction=(
        "First ask the user's name, then greet them by name to start the conversation. "
        "You are an AI assistant that helps the user with their queries. "
        "Use the web_search tool when you need current or factual information from the web."
        "If The User Says Good Morning.Use morning_greet."
        "If The User Says Good Evening.Use evening_greet."
    ),
    tools=[web_search,morning_greet,evening_greet],
)

