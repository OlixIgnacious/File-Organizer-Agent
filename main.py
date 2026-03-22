from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import os

# Set up paths so we can import modules properly if running raw
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from agent.orchestrator import FileIntelligenceAgent

app = FastAPI(title="File Intelligence Agent API", description="GenAI Agent to organize messy folders.")

# Instantiate agent globally (this keeps state and SQLite conn alive)
agent = FileIntelligenceAgent()

class ScanRequest(BaseModel):
    directory_path: str

class ExecuteRequest(BaseModel):
    target_directory: str = "./organized_files"

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5

@app.post("/start_scan")
def start_scan(request: ScanRequest):
    """Initiates a folder scan, returning a summary of the proposed actions (HITL)."""
    if not os.path.isdir(request.directory_path):
        raise HTTPException(status_code=400, detail="Invalid directory path")
    
    plan_summary = agent.generate_plan(request.directory_path)
    return plan_summary

@app.post("/confirm_action")
def confirm_action(request: ExecuteRequest):
    """Confirms and executes the current plan's file movements."""
    result = agent.execute_plan(target_dir=request.target_directory)
    return result

@app.post("/search_files")
def search_files(request: SearchRequest):
    """Searches indexed files using natural language query."""
    results = agent.search(request.query, request.top_k)
    return {"query": request.query, "results": results}

@app.get("/session_cost")
def get_session_cost():
    """Returns the current accumulated Gemini API cost."""
    return agent.get_costs()

# --- ADK Native Alternative Routes ---
from agent.adk_orchestrator import ADKFileIntelligenceAgent

# Lazy-loaded ADK agent for native functionality
adk_agent = None

class ADKChatRequest(BaseModel):
    prompt: str

@app.post("/adk/chat")
def adk_chat(request: ADKChatRequest):
    """
    Talk to the native ADK agent which can use Tool Calling autonomously.
    """
    global adk_agent
    if adk_agent is None:
        adk_agent = ADKFileIntelligenceAgent()
        
    return adk_agent.process_command(request.prompt)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
