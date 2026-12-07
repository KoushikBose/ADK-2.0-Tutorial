import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from tavily import TavilyClient

# Groq (LiteLLM "groq/" prefix). ADK loads GROQ_API_KEY from .env
groq_model = LiteLlm(
    model="groq/openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY"),
    # Groq's free tier allows 8000 tokens/minute. When a request hits that
    # limit, LiteLLM waits and retries instead of failing straight away.
    num_retries=5,
)

# Ollama Cloud. ADK loads OLLAMA_API_KEY from .env
ollama_model = LiteLlm(
    model="ollama_chat/gemma4:31b",
    api_base="https://ollama.com",
    api_key=os.getenv("OLLAMA_API_KEY"),
)


def web_search(query: str) -> dict:
    """Searches the web with Tavily for current, factual information.

    Args:
        query: The search query.

    Returns:
        A dict with a short answer and a list of results, each having a
        title, url and content snippet.
    """
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        return {"status": "error", "error_message": "TAVILY_API_KEY is not set."}
    try:
        response = TavilyClient(api_key=api_key).search(
            query=query,
            max_results=3,
            include_answer=True,
        )
        # Keep snippets short: every token returned here is sent back to the
        # model, and Groq's free tier caps tokens per minute.
        return {
            "status": "success",
            "answer": response.get("answer"),
            "results": [
                {
                    "title": r.get("title"),
                    "url": r.get("url"),
                    "content": (r.get("content") or "")[:300],
                }
                for r in response.get("results", [])
            ],
        }
    except Exception as e:
        return {"status": "error", "error_message": str(e)}


# Note: ADK's built-in `google_search` tool only works with Gemini models,
# so a plain function tool backed by Tavily is used for web search instead.
root_agent = Agent(
    name="My_First_Agent",
    model=groq_model,  # swap to ollama_model to use Ollama Cloud
    description="An example agent that answers user queries.",
    instruction=(
        "First ask the user's name, then greet them by name to start the conversation. "
        "You are an AI assistant that helps the user with their queries. "
        "Use the web_search tool when you need current or factual information from the web, "
        "and cite the source URLs you used."
    ),
    tools=[web_search],
)
