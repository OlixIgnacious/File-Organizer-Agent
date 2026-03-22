# File Intelligence Agent

A small FastAPI + Vertex AI (Gemini + Embeddings) project that scans "messy" image folders, detects duplicates, generates structured image metadata, stores semantic embeddings in SQLite for search, and safely moves files into organized subfolders.

## Features

- **Scan folders recursively** and detect duplicate images via MD5 hashing  
  - Implemented in [`tools/scan_directory.py`](tools/scan_directory.py)
- **Analyze images with Gemini Vision** to produce structured metadata (category, quality score, description)  
  - Implemented in [`tools/analyze_image.py`](tools/analyze_image.py) using [`services/gemini_client.py`](services/gemini_client.py)
- **Generate and store text embeddings** ("text-embedding-004") in SQLite for later semantic search  
  - Implemented in [`tools/generate_embedding.py`](tools/generate_embedding.py)
- **Semantic search** over indexed images using cosine similarity  
  - Implemented in [`tools/search_images.py`](tools/search_images.py)
- **Human-in-the-loop plan**: scan → propose actions → confirm → move files  
  - Core orchestrator: [`agent/orchestrator.py`](agent/orchestrator.py)
- **Safe file moves** (no deletes) into `Trash/`, `Review/`, or category folders  
  - Implemented in [`tools/move_files.py`](tools/move_files.py)
- **Session cost tracking** for Gemini calls  
  - Implemented in [`services/gemini_client.py`](services/gemini_client.py) + [`tools/get_cost_summary.py`](tools/get_cost_summary.py)

## Workspace layout

- **API server:** [main.py](main.py)
- **Core orchestration:** [agent/orchestrator.py](agent/orchestrator.py)
- **ADK agent (alternative):** [agent.py](agent.py), [agent/adk_orchestrator.py](agent/adk_orchestrator.py)
- **Tools:** [tools/](tools/)
- **Gemini client wrapper:** [services/gemini_client.py](services/gemini_client.py)
- **Mock data generation:** [scripts/generate_mocks.py](scripts/generate_mocks.py), [mock_messy_folder/](mock_messy_folder/)

## Requirements

See [requirements.txt](requirements.txt). Main dependencies:

- `fastapi`, `uvicorn`
- `google-cloud-aiplatform` (Vertex AI SDK)
- `google-adk` (optional ADK demo path)
- `numpy`

## Setup

### 1. Create a virtual environment & install dependencies

```sh
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows (PowerShell)
# .venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### 2. Configure environment variables

Create a .env (do not commit it). The repo’s .gitignore already excludes .env.

Example:

```sh
GEMINI_API_KEY="YOUR_KEY_HERE"
GEMINI_MODEL="gemini-1.5-flash-001"
```

Notes:

The runtime uses Vertex AI; ensure your Google Cloud auth is configured (ADC / gcloud auth application-default login) and your project has Vertex AI enabled.
services/gemini_client.py reads GEMINI_MODEL.

### 3. Generate sample data (optional)

```sh
python scripts/generate_mocks.py
```

This populates mock_messy_folder/ with a few downloaded images and a deliberate duplicate.

### 4. Run the FastAPI server

```sh
uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

## API endpoints

### POST /start_scan

Creates a plan (HITL) by scanning + analyzing images.
Handler: main.start_scan → agent.orchestrator.FileIntelligenceAgent.generate_plan
Request body:

```json
{ "directory_path": "./mock_messy_folder" }
```

### POST /confirm_action

Executes the last plan (moves files safely).
Handler: main.confirm_action → agent.orchestrator.FileIntelligenceAgent.execute_plan
Request body:

```json
{ "target_directory": "./organized_files" }
```

### POST /search_files

Searches previously indexed embeddings.
Handler: main.search_files → agent.orchestrator.FileIntelligenceAgent.search → tools.search_images.search_images
Request body:

```json
{ "query": "a photo of a cat", "top_k": 5 }
```

### GET /session_cost

Returns accumulated Gemini session cost.
Handler: main.get_session_cost → agent.orchestrator.FileIntelligenceAgent.get_costs

## Run the ADK demo flow (optional)

This path uses agent.py and the script scripts/test_adk.py:

```sh
python scripts/test_adk.py
```

## Notes / Known issues

- tools/search_images.py currently contains ... placeholders in the full file contents shown, so search may be incomplete until those stubs are implemented.
- agent.py imports fileIntelligenceAgent.tools... in several places (e.g. agent.search_images_tool), while other modules import tools.../services... directly. Unify imports to avoid ModuleNotFoundError depending on how you run the project.
- SQLite embeddings search does a full scan + cosine similarity in Python (tools.search_images.search_images); it’s fine for small datasets but not designed for large-scale indexing.

## License

