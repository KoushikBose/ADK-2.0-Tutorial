import os

import google.auth
from google.adk.agents import Agent
from google.adk.integrations.bigquery import BigQueryCredentialsConfig
from google.adk.integrations.bigquery import BigQueryToolset
from google.adk.integrations.bigquery.config import BigQueryToolConfig
from google.adk.integrations.bigquery.config import WriteMode
from google.adk.models.lite_llm import LiteLlm
from google.oauth2 import service_account

# --- Model ---------------------------------------------------------------
# Groq (LiteLLM "groq/" prefix). ADK loads GROQ_API_KEY from .env
groq_model = LiteLlm(
    model="groq/openai/gpt-oss-20b",
    api_key=os.getenv("GROQ_API_KEY"),
    num_retries=5,
)

# --- BigQuery credentials ------------------------------------------------
# Option 1: a service account key file. Set in .env:
#   GOOGLE_APPLICATION_CREDENTIALS=C:/path/to/service-account.json
# Option 2: Application Default Credentials. Run once in a terminal:
#   gcloud auth application-default login
BIGQUERY_SCOPES = ["https://www.googleapis.com/auth/bigquery"]

key_file = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
if key_file and os.path.exists(key_file):
    credentials = service_account.Credentials.from_service_account_file(
        key_file, scopes=BIGQUERY_SCOPES
    )
    detected_project = credentials.project_id
else:
    credentials, detected_project = google.auth.default(scopes=BIGQUERY_SCOPES)

credentials_config = BigQueryCredentialsConfig(credentials=credentials)

# --- BigQuery tool settings ----------------------------------------------
# The project that runs (and is billed for) queries. Set GOOGLE_CLOUD_PROJECT
# in .env, otherwise the project from the credentials is used.
project_id = os.getenv("GOOGLE_CLOUD_PROJECT") or detected_project

tool_config = BigQueryToolConfig(
    write_mode=WriteMode.BLOCKED,  # read-only: SELECT queries only
    compute_project_id=project_id,
    default_project_id=project_id,
    default_dataset_id=os.getenv("BIGQUERY_DATASET"),  # optional
    maximum_bytes_billed=10 * 1024**3,  # stop any query scanning > 10 GB
    max_query_result_rows=50,
)

bigquery_toolset = BigQueryToolset(
    credentials_config=credentials_config,
    bigquery_tool_config=tool_config,
    # Only the core tools; the rest (forecast, ask_data_insights, ...) need
    # extra APIs or Gemini-specific features.
    tool_filter=[
        "list_dataset_ids",
        "get_dataset_info",
        "list_table_ids",
        "get_table_info",
        "execute_sql",
    ],
)

root_agent = Agent(
    name="Big_Query_Tool_Agent",
    model=groq_model,
    description="An agent that answers questions using data in Google BigQuery.",
    instruction=(
        f"You are a data analyst with access to Google BigQuery. "
        f"The default project is '{project_id}'. "
        "To answer a question: list the datasets and tables, read the table "
        "schema with get_table_info, then write a GoogleSQL query and run it "
        "with execute_sql. Always use fully qualified table names "
        "(`project.dataset.table`) and add a LIMIT to exploratory queries. "
        "You can only read data; never try to modify it. "
        "Explain the result in plain language and show the SQL you ran."
    ),
    tools=[bigquery_toolset],
)
