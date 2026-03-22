import os
import shutil
from typing import List, Dict

def move_files(plan_actions: List[Dict[str, str]], base_target_dir: str = "./organized_files") -> List[Dict[str, str]]:
    """
    Executes a list of file movements safely without deleting any files.
    plan_actions format:
    [{"file_path": "/path/to/img.jpg", "action": "trash", "category": "junk"}, ...]
    """
    if not os.path.exists(base_target_dir):
        os.makedirs(base_target_dir, exist_ok=True)
        
    trash_dir = os.path.join(base_target_dir, "Trash")
    review_dir = os.path.join(base_target_dir, "Review")
    
    moved_files = []
    
    for action_item in plan_actions:
        src_path = action_item.get("file_path")
        action = action_item.get("action")
        category = action_item.get("category", "Uncategorized")
        
        if not src_path or not os.path.exists(src_path):
            continue
            
        file_name = os.path.basename(src_path)
        dest_path = None
        
        if action == "trash":
            os.makedirs(trash_dir, exist_ok=True)
            dest_path = os.path.join(trash_dir, file_name)
        elif action == "review":
            os.makedirs(review_dir, exist_ok=True)
            dest_path = os.path.join(review_dir, file_name)
        elif action == "keep":
            category_dir = os.path.join(base_target_dir, category)
            os.makedirs(category_dir, exist_ok=True)
            dest_path = os.path.join(category_dir, file_name)
            
        if dest_path:
            # Handle collision cases
            if os.path.exists(dest_path):
                if os.path.samefile(src_path, dest_path):
                    continue # Already there
                    
                counter = 1
                original_dest = dest_path
                name, ext = os.path.splitext(file_name)
                while os.path.exists(dest_path):
                    dest_path = os.path.join(os.path.dirname(original_dest), f"{name}_{counter}{ext}")
                    counter += 1
                    
            shutil.move(src_path, dest_path)
            moved_files.append({"src": src_path, "dest": dest_path})

    return moved_files
