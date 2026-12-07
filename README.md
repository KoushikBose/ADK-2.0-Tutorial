# ADK 2.0 Tutorial

Example agents built with [Google's Agent Development Kit (ADK)](https://google.github.io/adk-docs/) 2.x. Each folder is a self-contained agent that shows a different way to give an agent tools. The models run on Groq or Ollama through LiteLLM, so no Gemini API key is needed.

## Agents

| Folder | What it shows | What the agent does | Extra requirements |
| --- | --- | --- | --- |
| [My_First_Agent](My_First_Agent/) | A basic agent with function tools | Greets you and searches the web | Tavily key |
| [Function_Tool_Agent](Function_Tool_Agent/) | Plain Python functions as tools | Creates and deletes GitHub repositories | GitHub token |
| [Langchain_Tool_Agent](Langchain_Tool_Agent/) | Wrapping a LangChain tool | Answers questions from Wikipedia | None |
| [Crew_AI_Tool_Agent](Crew_AI_Tool_Agent/) | Wrapping CrewAI tools | Reports recent Google release notes | Tavily key |
| [Big_Query_Tool_Agent](Big_Query_Tool_Agent/) | ADK's built-in BigQuery toolset | Answers questions from BigQuery data (read-only) | Google Cloud credentials |
| [SqlLite_Agent](SqlLite_Agent/) | Custom database tools | Answers questions about a sample refund database (read-only) | None |

All agents also need a model provider key (Groq or Ollama).

## Setup

Tested with Python 3.12 and `google-adk` 2.15.1.

```bash
git clone https://github.com/KoushikBose/ADK-2.0-Tutorial.git
cd ADK-2.0-Tutorial

python -m venv .venv
.venv\Scripts\activate          # Windows
source .venv/bin/activate       # macOS / Linux

pip install google-adk litellm tavily-python requests crewai crewai-tools langchain-community wikipedia google-cloud-bigquery
```

## Configuration

Create a `.env` file in the project root and fill in what the agents you want to run need:

```env
# Model providers
GROQ_API_KEY=
OLLAMA_API_KEY=                 # Ollama Cloud only

# Web search (My_First_Agent, Crew_AI_Tool_Agent)
TAVILY_API_KEY=

# Function_Tool_Agent
GITHUB_TOKEN=

# Big_Query_Tool_Agent
GOOGLE_APPLICATION_CREDENTIALS= # path to a service account key file
GOOGLE_CLOUD_PROJECT=
BIGQUERY_DATASET=               # optional
```

`.env` and service account key files are listed in `.gitignore`. Keep them out of version control.

### Choosing a model

| Agent | Variable | Default |
| --- | --- | --- |
| Function_Tool_Agent, Langchain_Tool_Agent | `MODEL_PROVIDER` (`groq` or `ollama`) | `groq` |
| Crew_AI_Tool_Agent | `MODEL_PROVIDER` or `LLM_PROVIDER` | `groq` |
| SqlLite_Agent | `LLM_PROVIDER` (`groq` or `ollama`) | `ollama` |
| My_First_Agent, Big_Query_Tool_Agent | Set in code | Groq |

`OLLAMA_MODEL` and `OLLAMA_API_BASE` override the Ollama model and server. The defaults differ between agents:

- **SqlLite_Agent** uses Ollama Cloud (`https://ollama.com`, `gemma4:31b`).
- **Function, LangChain and CrewAI agents** use a local Ollama (`http://localhost:11434`, `llama3.2`). Run `ollama pull llama3.2` first.

## Running

Run these from the project root:

```bash
adk web                         # browser UI; pick an agent from the list
adk run SqlLite_Agent           # chat with one agent in the terminal
```

## Agent notes

### Function_Tool_Agent

The token needs permission to create repositories, plus delete permission (`delete_repo` on a classic token) if you want to delete them.

> **Warning:** deleting a repository is permanent. The agent is instructed to ask for confirmation first, but that check relies on the model following instructions. Use a test account or a narrowly scoped token.

### Big_Query_Tool_Agent

Either set `GOOGLE_APPLICATION_CREDENTIALS`, or sign in with Application Default Credentials:

```bash
gcloud auth application-default login
```

Writes are blocked, queries are capped at 10 GB billed, and results are limited to 50 rows.

### SqlLite_Agent

The sample database is included. To reset it:

```bash
python SqlLite_Agent/database.py
```

It has four tables: `refund_policies`, `customers`, `orders` and `refund_requests`. Try asking:

- "Which refund requests are still pending?"
- "What is the refund window for electronics?"

## Troubleshooting

**Rate limit errors on Groq:** the free tier limits tokens per minute. Most agents retry automatically; if errors continue, wait a minute or switch to Ollama.
