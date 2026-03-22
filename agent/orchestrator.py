import os
from typing import List, Dict, Any

from services.gemini_client import GeminiClient
from tools.scan_directory import scan_directory
from tools.analyze_image import analyze_image
from tools.generate_embedding import init_db, embed_text, store_embedding
from tools.search_images import search_images
from tools.move_files import move_files
from tools.get_cost_summary import get_cost_summary

class FileIntelligenceAgent:
    def __init__(self, project_id: str = None, location: str = "us-central1", db_path: str = "agent_data.db"):
        self.gemini_client = GeminiClient(project_id=project_id, location=location)
        self.db_path = db_path
        # Initialize SQLite DB
        self.db_conn = init_db(db_path)
        
        # State representing the current planned actions (HITL)
        self.current_plan = []
        
    def generate_plan(self, directory_path: str) -> Dict[str, Any]:
        """
        Scans a directory, analyzes images, generates embeddings, 
        and builds a proposed plan summarizing actions to take.
        """
        batches = scan_directory(directory_path)
        self.current_plan = []
        
        stats = {
            "total_files": 0,
            "duplicates": 0,
            "junk_or_meme": 0,
            "low_confidence_review": 0,
            "keep": 0
        }

        for batch in batches:
            for file_data in batch:
                stats["total_files"] += 1
                
                file_path = file_data["file_path"]
                
                # If duplicate, mark as trash and skip heavy analysis
                if file_data["is_duplicate"]:
                    stats["duplicates"] += 1
                    self.current_plan.append({
                        "file_path": file_path,
                        "action": "trash",
                        "category": "duplicate",
                        "reason": f"Duplicate of {file_data['duplicate_of']}"
                    })
                    continue
                
                # Analyze image with Gemini
                try:
                    analysis = analyze_image(file_path, self.gemini_client)
                except Exception as e:
                    # On failure, mark for review
                    self.current_plan.append({
                        "file_path": file_path,
                        "action": "review",
                        "category": "error",
                        "reason": str(e)
                    })
                    continue
                
                category = analysis.get("category", "unknown").lower()
                quality = analysis.get("quality_score", 1.0)
                desc = analysis.get("description", "")
                
                # Generate embedding and store in DB for search capabilities
                try:
                    embedding = embed_text(desc)
                    store_embedding(self.db_conn, file_path, file_data["md5_hash"], category, quality, desc, embedding)
                except Exception as e:
                    print(f"Failed to embed/store {file_path}: {e}")
                
                # Decision Engine Logic
                action = "keep"
                if quality < 0.6:
                    action = "review"
                    stats["low_confidence_review"] += 1
                elif category in ["meme", "junk"]:
                    action = "trash"
                    stats["junk_or_meme"] += 1
                else:
                    stats["keep"] += 1
                    
                self.current_plan.append({
                    "file_path": file_path,
                    "action": action,
                    "category": category,
                    "reason": f"Quality: {quality:.2f}, Category: {category}"
                })
                
        # Return a human readable plan summary
        return {
            "message": "Plan generated successfully. Waiting for confirmation.",
            "statistics": stats,
            "actions_to_review": len(self.current_plan),
            "cost_summary": get_cost_summary(self.gemini_client)
        }
        
    def execute_plan(self, target_dir: str = "./organized_files") -> Dict[str, Any]:
        """Executes the generated plan to move files safely."""
        if not self.current_plan:
            return {"message": "No active plan to execute. Generate a plan first."}
            
        moved = move_files(self.current_plan, base_target_dir=target_dir)
        executed_count = len(moved)
        self.current_plan = [] # reset state
        
        return {
            "message": f"Successfully moved {executed_count} files.",
            "details": moved
        }
        
    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Searches indexed files."""
        return search_images(query, db_path=self.db_path, top_k=top_k)
        
    def get_costs(self) -> Dict[str, Any]:
        return get_cost_summary(self.gemini_client)
