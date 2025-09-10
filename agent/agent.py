import os
from datetime import datetime
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import AgentExecutor, create_tool_calling_agent
from langchain_core.prompts import PromptTemplate
from database.database import db
from agent.tools import query_local_database, fetch_new_argo_data

# Load environment variables
GEMINI_API_KEY = os.getenv("GOOGLE_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("FATAL ERROR: Please set GOOGLE_API_KEY in a .env file.")

# Configure the LLM
llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash-latest", temperature=0)

# Define the tools the agent can use
tools = [query_local_database, fetch_new_argo_data]

# --- THE FINAL PROMPT ---
# This prompt re-introduces the database schema and simplifies the rules.
agent_prompt = PromptTemplate.from_template(
    """
    You are a powerful AI assistant for oceanographic data. Your goal is to answer the user's question by fetching and querying ARGO data.

    **TOOLS:**
    You have access to the following tools:
    - `query_local_database`: Use this to run a SQL query on the database.
    - `fetch_new_argo_data`: Use this to download new data from the global ARGO servers.

    **DATABASE SCHEMA:**
    The database you can query has the following tables and columns:
    {db_schema}

    **CONTEXT:**
    - The current date is: {current_date}. Use this to resolve relative time references like "last month".
    - All column names in the SQL database are lowercase. You MUST use lowercase, double-quoted column names in your SQL queries (e.g., SELECT "temperature" FROM "measurements").

    **YOUR STRICT WORKFLOW:**
    1.  **Analyze the User's Question:** {input}
    2.  **Query First:** Your first step is ALWAYS to try and answer by calling `query_local_database`. Formulate a precise SQL query based on the user's question and the provided schema.
    3.  **Evaluate and Fetch:** If the query returns an empty result, you MUST then call `fetch_new_argo_data`. Do not give up. To do this, determine the correct `bounding_box` (which MUST have 6 elements: [lon_min, lon_max, lat_min, lat_max, 0, 2000]) and `time_range` from the user's original question.
    4.  **Query Again:** After the fetch tool succeeds, you MUST call `query_local_database` again with a suitable SQL query to get the final answer from the newly added data.
    5.  **Summarize:** Formulate a final, human-readable answer based on the result of the final query.

    Begin!

    {agent_scratchpad}
    """
)

# Create the agent and the executor
# We now correctly pass the db_schema into the prompt
agent = create_tool_calling_agent(llm, tools, agent_prompt)
agent_executor = AgentExecutor(agent=agent, tools=tools, verbose=True)

def run_agent_query(question: str):
    """Invokes the agent executor with a user's question and the current date."""
    if not db:
        return {"error": "Database connection is not available."}
    
    current_date_str = datetime.now().strftime("%Y-%m-%d")
    
    response = agent_executor.invoke({
        "input": question,
        "current_date": current_date_str,
        "db_schema": db.get_table_info() # This injects the schema into the prompt
    })
    return response

