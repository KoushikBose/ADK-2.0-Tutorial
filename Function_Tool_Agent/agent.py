import os

import requests
from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

# --- Model (same setup as the other agents) ------------------------------
groq_model = LiteLlm(
    model="groq/openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY"),
    num_retries=5,
)

ollama_model = LiteLlm(
    model=f"ollama_chat/{os.getenv('OLLAMA_MODEL', 'llama3.2')}",
    api_base=os.getenv("OLLAMA_API_BASE", "http://localhost:11434"),
)

# Pick the model with MODEL_PROVIDER=groq|ollama in .env (default: groq).
MODEL_PROVIDER = os.getenv("MODEL_PROVIDER", "groq").lower()
selected_model = ollama_model if MODEL_PROVIDER == "ollama" else groq_model

# --- GitHub helpers -------------------------------------------------------
GITHUB_API = "https://api.github.com"


def _headers() -> dict:
    return {
        "Authorization": f"Bearer {os.getenv('GITHUB_TOKEN', '')}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def create_github_repo(name: str, description: str = "", private: bool = True) -> dict:
    """Creates a new GitHub repository for the authenticated user.

    Args:
        name: Repository name, e.g. "my-new-project".
        description: Optional short description of the repository.
        private: True for a private repository (default), False for public.

    Returns:
        A dict with status "success" and the repo URL, or status "error"
        and an error message.
    """
    if not os.getenv("GITHUB_TOKEN"):
        return {"status": "error", "message": "GITHUB_TOKEN is not set."}
    resp = requests.post(
        f"{GITHUB_API}/user/repos",
        headers=_headers(),
        json={"name": name, "description": description, "private": private},
        timeout=30,
    )
    if resp.status_code == 201:
        data = resp.json()
        return {
            "status": "success",
            "full_name": data["full_name"],
            "url": data["html_url"],
            "private": data["private"],
        }
    return {
        "status": "error",
        "message": f"{resp.status_code}: {resp.json().get('message', resp.text)}",
    }


def delete_github_repo(owner: str, name: str, confirm: bool = False) -> dict:
    """Permanently deletes a GitHub repository. This cannot be undone.

    Only call with confirm=True after the user has explicitly confirmed
    they want this exact repository deleted.

    Args:
        owner: The GitHub username or organization that owns the repo.
        name: The repository name.
        confirm: Must be True to actually delete.

    Returns:
        A dict with status "success" or "error".
    """
    if not confirm:
        return {
            "status": "error",
            "message": f"Not deleted. Ask the user to confirm deleting {owner}/{name}, "
            "then call again with confirm=True.",
        }
    if not os.getenv("GITHUB_TOKEN"):
        return {"status": "error", "message": "GITHUB_TOKEN is not set."}
    resp = requests.delete(
        f"{GITHUB_API}/repos/{owner}/{name}", headers=_headers(), timeout=30
    )
    if resp.status_code == 204:
        return {"status": "success", "message": f"Deleted {owner}/{name}."}
    return {
        "status": "error",
        "message": f"{resp.status_code}: {resp.json().get('message', resp.text)}",
    }


root_agent = Agent(
    name="Function_Tool_Agent",
    model=selected_model,
    description="An agent that creates and deletes GitHub repositories.",
    instruction=(
        "You manage GitHub repositories using two tools: create_github_repo "
        "and delete_github_repo.\n\n"
        "CREATING a repo: when the user asks to create a repo, do NOT call "
        "create_github_repo right away. First ask the user for any of these "
        "they have not already given:\n"
        "1. Repository name\n"
        "2. Visibility: Public or Private\n"
        "3. Description (they may say 'none')\n"
        "Ask for all missing items in a single message, wait for the answers, "
        "then call the tool. Never guess or assume visibility or description. "
        "Report the repo URL after creating.\n\n"
        "DELETING a repo: when the user asks to delete a repo, do NOT call "
        "delete_github_repo right away. First ask for:\n"
        "1. The GitHub username (owner) of the repo\n"
        "2. The repository name\n"
        "Then state the exact owner/name, warn that deletion is permanent, and "
        "get an explicit 'yes' before calling delete_github_repo with "
        "confirm=True.\n\n"
        "Report any error message plainly."
    ),
    tools=[create_github_repo, delete_github_repo],
)
