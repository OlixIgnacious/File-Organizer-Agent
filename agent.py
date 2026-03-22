import os
import sys

# Ensure ADK runtime has the root folder in its path to find our modules
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Modularized Model Configuration (override via environment variables in .env)
AGENT_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

from google.adk.agents import Agent
from typing import List, Dict

def scan_directory_tool(directory_path: str) -> list:
    """Scans a local directory and returns batched metadata including md5 hashes. ALWAYS use this first to understand what files exist."""
    import os
    from fileIntelligenceAgent.tools.scan_directory import scan_directory
    
    # Route ambiguous chat prompts to the true working directory
    if directory_path == "../mock_messy_folder":
        directory_path = "fileIntelligenceAgent/mock_messy_folder"
        
    if not os.path.exists(directory_path):
        return [{"error": f"Failsafe triggered: The directory '{directory_path}' does not exist. Please politely ask the user to provide the exact, absolute path to the directory."}]
        
    result = scan_directory(directory_path)
    # Return a slice to avoid overflowing the LLM context limits with massive folders
    return result[0][:20] if result else []

def move_files_tool(plan_actions: List[Dict[str, str]]) -> str:
    """
    Moves evaluated files into organized subfolders or Trash without deleting anything.
    `plan_actions` must be a list of dictionaries with structure: 
    [{"file_path": "/path/...", "action": "trash|review|keep", "category": "category_name"}]
    """
    import os
    from fileIntelligenceAgent.tools.move_files import move_files
    result = move_files(plan_actions)
    
    if not result:
        return "No files were moved. Ensure paths are valid and permissions are correct."
        
    summary = f"Successfully executed the plan. Safely moved {len(result)} files:\n"
    for move in result:
        summary += f"- {os.path.basename(move['src'])} -> {move['dest']}\n"
        
    return summary

def index_directory_tool(directory_path: str) -> str:
    """
    Analyzes all images in a directory, generates visual descriptions, 
    and stores their embeddings in the database so they can be searched later.
    ALWAYS run this before using search_images_tool if the directory hasn't been indexed.
    """
    import os
    from fileIntelligenceAgent.tools.scan_directory import scan_directory
    from fileIntelligenceAgent.tools.analyze_image import analyze_image
    from fileIntelligenceAgent.tools.generate_embedding import init_db, embed_text, store_embedding
    from fileIntelligenceAgent.services.gemini_client import GeminiClient
    
    if directory_path == "../mock_messy_folder":
        directory_path = "fileIntelligenceAgent/mock_messy_folder"
        
    if not os.path.exists(directory_path):
        return f"Error: Directory '{directory_path}' does not exist."
        
    client = GeminiClient()
    db_conn = init_db()
    batches = scan_directory(directory_path)
    indexed = 0
    errors = 0
    
    for batch in batches:
        for file_data in batch:
            if file_data["is_duplicate"]: continue
            try:
                # 1. Analyze visually
                analysis = analyze_image(file_data["file_path"], client)
                desc = analysis.get("description", "")
                cat = analysis.get("category", "unknown")
                qual = analysis.get("quality_score", 1.0)
                
                # 2. Embed description
                emb = embed_text(desc)
                
                # 3. Store in SQLite
                store_embedding(db_conn, file_data["file_path"], file_data["md5_hash"], cat, qual, desc, emb)
                indexed += 1
            except Exception as e:
                errors += 1
                
    return f"Successfully indexed {indexed} images. {errors} failed."

def search_images_tool(natural_language_query: str) -> str:
    """
    Searches indexed images based on visual contents and natural language queries using embeddings.
    Only works if the images have been indexed first.
    Returns the top matches formatted as a string.
    """
    from fileIntelligenceAgent.tools.search_images import search_images
    
    try:
        results = search_images(natural_language_query, top_k=5)
        if not results:
            return "No matching images found. Have you indexed the directory yet?"
            
        summary = f"Top matches for '{natural_language_query}':\n"
        for idx, r in enumerate(results):
            summary += f"{idx+1}. {r['file_path']} (Category: {r['category']}, Similarity: {r['similarity_score']:.2f})\n   Description: {r['description']}\n"
        return summary
    except Exception as e:
        return f"Search failed: {e}. Ensure agent_data.db exists and contains embeddings."

# The central ADK instantiation that `adk web` Auto-Detects
root_agent = Agent(
    name="file_intelligence_agent",
    model=AGENT_MODEL,
    description="An advanced AI agent capable of organizing messy local folders by combining scan tools and file movement protocols.",
    instruction="""You are the File Intelligence Agent, an expert file organizer and metadata analyst. 
When the user first interacts with you, says hello, or asks what you can do, politely greet them and prominently present these 3 clear options to get started:
- "Scan and Organize": Meticulously scan a folder, classify the files, and neatly move them into categorized subfolders (like Trash, Memes, or Photos).
- "Index Directory": Analyze the visual contents of all images in a folder using Gemini Vision, and save their embeddings.
- "Search Images": Search through previously indexed folders using natural language (e.g., 'find a picture of a flower').

When asked to clean or organize a folder:
1. First, meticulously call `scan_directory_tool` to see exactly what files exist.
2. Evaluate their likely purpose based on filenames or known structures.
3. Formulate a list of actions mapping them to categories or the trash.
4. Finally, securely call `move_files_tool` with your generated action plan.

When asked to search for specific content based on what's visible inside images:
1. You MUST first call `index_directory_tool` to let the Vision models analyze and embed everything.
2. Then, confidently call `search_images_tool` to query the generated semantic embeddings and return matches.
""",
    tools=[scan_directory_tool, move_files_tool, index_directory_tool, search_images_tool]
)
