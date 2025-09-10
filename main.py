from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from agent.agent import run_agent_query # Import the agent runner
from dotenv import load_dotenv
load_dotenv()

app = FastAPI(
    title="FloatChat Agentic API",
    description="An intelligent agent that can fetch new ARGO data on-demand and answer questions about it.",
    version="3.0.0",
)

class QueryRequest(BaseModel):
    question: str

@app.post("/query")
async def handle_query(request: QueryRequest):
    print(f"--- API received question: {request.question} ---")
    try:
        # Call the agent executor and get the response
        agent_response = run_agent_query(request.question)
        final_output = agent_response.get('output', 'Agent did not produce a final output.')
        return {"response": final_output}
    except Exception as e:
        print(f"An error occurred during agent execution: {e}")
        raise HTTPException(status_code=500, detail=f"An error occurred: {str(e)}")

@app.get("/")
def read_root():
    return {"status": "FloatChat Agentic API is running"}