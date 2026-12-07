import os

from google.adk.agents import Agent
from google.adk.integrations.langchain import LangchainTool
from google.adk.models.lite_llm import LiteLlm
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper

# --- Model ---------------------------------------------------------------
# Groq (LiteLLM "groq/" prefix). ADK loads GROQ_API_KEY from .env
groq_model = LiteLlm(
    model="groq/openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY"),
    # Groq's free tier allows 8000 tokens/minute; retry instead of failing.
    num_retries=5,
)

# Ollama (local) via LiteLLM. Use the "ollama_chat/" prefix, not "ollama/":
# ADK's docs note that "ollama/" can loop on tool calls.
# Pull a model that supports tool calling first, e.g. `ollama pull llama3.2`.
ollama_model = LiteLlm(
    model=f"ollama_chat/{os.getenv('OLLAMA_MODEL', 'llama3.2')}",
    api_base=os.getenv("OLLAMA_API_BASE", "http://localhost:11434"),
)

# Pick the model with MODEL_PROVIDER=groq|ollama in .env (default: groq).
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "groq").lower()
selected_model = ollama_model if MODEL_PROVIDER == "ollama" else groq_model

# --- LangChain Wikipedia tool --------------------------------------------
# No API key needed. Keep results small: every character returned is sent
# back to the model, and Groq's free tier caps tokens per minute.
wikipedia_wrapper = WikipediaAPIWrapper(
    top_k_results=2,
    doc_content_chars_max=2000,
    lang="en",
)

# LangchainTool adapts the LangChain tool into an ADK tool.
wikipedia_tool = LangchainTool(
    tool=WikipediaQueryRun(api_wrapper=wikipedia_wrapper),
    name="wikipedia",
    description=(
        "Searches Wikipedia and returns summaries of the best matching pages. "
        "Input should be a short search query, such as a person, place, "
        "event or concept."
    ),
)

root_agent = Agent(
    name="Langchain_Tool_Agent",
    model=selected_model,
    description="An agent that answers questions using a LangChain Wikipedia tool.",
    instruction=(
        "You are a helpful research assistant. "
        "Use the wikipedia tool to look up facts about people, places, events "
        "and concepts before answering. Pass it a short search query, not a "
        "full sentence. If the first search is not relevant, try a different "
        "query. Answer in plain language based on what the tool returned, "
        "name the Wikipedia page(s) you used, and say so if Wikipedia did not "
        "have the answer."
    ),
    tools=[wikipedia_tool],
)
