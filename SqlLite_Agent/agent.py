"""SQLite agent (Google ADK 2.x).

Connects to refund_policy.db (created by database.py) and answers questions by
fetching data from it. The connection is opened read-only, so the agent can
look at the data but never change it.

Run from the Google_Adk folder:
    adk web          # then pick "SqlLite_Agent" in the browser
    adk run SqlLite_Agent
"""

import os
import sqlite3
from pathlib import Path

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

DB_PATH = Path(__file__).resolve().parent / "refund_policy.db"

# Free tiers cap tokens per minute, and every row returned is sent back to the
# model, so results are capped at this many rows.
MAX_ROWS = 50


def _connect() -> sqlite3.Connection:
    """Opens the database read-only. Fails if the file does not exist."""
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"{DB_PATH.name} not found. Run 'python database.py' first to create it."
        )
    conn = sqlite3.connect(f"{DB_PATH.as_uri()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    return conn


def list_tables() -> dict:
    """Lists every table in the SQLite database with its row count.

    Returns:
        A dict with a list of tables, each having a name and row_count.
    """
    try:
        with _connect() as conn:
            names = [
                r["name"]
                for r in conn.execute(
                    "SELECT name FROM sqlite_master "
                    "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
                )
            ]
            tables = [
                {
                    "name": n,
                    "row_count": conn.execute(f'SELECT COUNT(*) FROM "{n}"').fetchone()[0],
                }
                for n in names
            ]
        return {"status": "success", "tables": tables}
    except Exception as e:
        return {"status": "error", "error_message": str(e)}


def describe_table(table_name: str) -> dict:
    """Shows the columns of a table and how it links to other tables.

    Args:
        table_name: The name of the table, for example "orders".

    Returns:
        A dict with the table's columns (name, type, not_null, primary_key)
        and its foreign keys.
    """
    try:
        with _connect() as conn:
            exists = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
                (table_name,),
            ).fetchone()
            if not exists:
                return {
                    "status": "error",
                    "error_message": f"Table '{table_name}' does not exist. Use list_tables.",
                }
            columns = [
                {
                    "name": c["name"],
                    "type": c["type"],
                    "not_null": bool(c["notnull"]),
                    "primary_key": bool(c["pk"]),
                }
                for c in conn.execute(f'PRAGMA table_info("{table_name}")')
            ]
            
            foreign_keys = [
                {"column": f["from"], "references": f'{f["table"]}.{f["to"]}'}
                for f in conn.execute(f'PRAGMA foreign_key_list("{table_name}")')
            ]
        return {
            "status": "success",
            "table": table_name,
            "columns": columns,
            "foreign_keys": foreign_keys,
        }
    except Exception as e:
        return {"status": "error", "error_message": str(e)}


def run_sql_query(query: str) -> dict:
    """Runs a read-only SQL SELECT query on the SQLite database and returns the rows.

    Args:
        query: A single SQLite SELECT (or WITH ... SELECT) statement.

    Returns:
        A dict with the column names, the rows (as dicts), the row count and
        whether the result was cut off at the row limit.
    """
    statement = query.strip().rstrip(";").strip()
    if not statement.lower().startswith(("select", "with")):
        return {
            "status": "error",
            "error_message": "Only SELECT queries are allowed; this agent is read-only.",
        }
    try:
        with _connect() as conn:
            cursor = conn.execute(statement)
            rows = cursor.fetchmany(MAX_ROWS + 1)
            columns = [d[0] for d in cursor.description] if cursor.description else []
        truncated = len(rows) > MAX_ROWS
        rows = [dict(r) for r in rows[:MAX_ROWS]]
        return {
            "status": "success",
            "columns": columns,
            "rows": rows,
            "row_count": len(rows),
            "truncated": truncated,
        }
    except Exception as e:
        return {"status": "error", "error_message": str(e)}


def _build_model() -> LiteLlm:
    """Picks the LLM from LLM_PROVIDER in .env: "ollama" (default) or "groq".

    ADK loads .env before importing this module, so the API keys are available.
    """
    provider = os.getenv("LLM_PROVIDER", "ollama").strip().lower()

    if provider == "ollama":
        # Ollama Cloud by default; set OLLAMA_API_BASE=http://localhost:11434
        # (and OLLAMA_MODEL to a model you have pulled) to use a local Ollama.
        return LiteLlm(
            model=f"ollama_chat/{os.getenv('OLLAMA_MODEL', 'gemma4:31b')}",
            api_base=os.getenv("OLLAMA_API_BASE", "https://ollama.com"),
            api_key=os.getenv("OLLAMA_API_KEY"),
            num_retries=3,
        )

    if provider == "groq":
        return LiteLlm(
            model="groq/openai/gpt-oss-20b",
            api_key=os.getenv("GROQ_API_KEY"),
            num_retries=5,
        )

    raise ValueError(f"Unknown LLM_PROVIDER '{provider}'. Use 'ollama' or 'groq'.")


root_agent = Agent(
    name="SqlLite_Agent",
    model=_build_model(),
    description="Answers questions about refund policies, customers, orders and "
    "refund requests by fetching data from a SQLite database.",
    instruction=(
        "You are a data assistant for a refund-policy SQLite database. "
        "The database has the tables refund_policies, customers, orders and refund_requests. "
        "To answer a question:\n"
        "1. If you are unsure of a table's columns, call describe_table first "
        "(or list_tables to see all tables).\n"
        "2. Write one SQLite SELECT query and call run_sql_query. Use JOINs across "
        "tables when needed and add LIMIT for large results.\n"
        "3. If the query returns an error, fix the SQL and try again.\n"
        "4. Answer in plain language, and show tabular results as a markdown table.\n"
        "Never make up data: only report what the queries return. "
        "You can only read data; if the user asks to insert, update or delete, "
        "explain that this agent is read-only."
    ),
    tools=[list_tables, describe_table, run_sql_query],
)
