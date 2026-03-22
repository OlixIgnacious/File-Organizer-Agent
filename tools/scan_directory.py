import os
import hashlib
from typing import List, Dict, Any

def compute_md5(file_path: str, chunk_size: int = 8192) -> str:
    """Computes the MD5 hash of a file efficiently by reading in chunks."""
    md5_hash = hashlib.md5()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(chunk_size), b""):
            md5_hash.update(chunk)
    return md5_hash.hexdigest()

def scan_directory(directory_path: str, batch_size: int = 100) -> List[List[Dict[str, Any]]]:
    """
    Scans a directory recursively, computes MD5 hashes, and detects duplicates.
    Returns structured results in batches (List of List of dicts).
    """
    if not os.path.exists(directory_path):
        raise ValueError(f"Directory {directory_path} does not exist.")

    seen_hashes = {}
    batches = []
    current_batch = []
    
    # Supported image extensions for our case
    valid_exts = {".jpg", ".jpeg", ".png", ".webp", ".heic"}

    for root, _, files in os.walk(directory_path):
        for file in files:
            ext = os.path.splitext(file)[1].lower()
            if ext not in valid_exts:
                continue
                
            file_path = os.path.join(root, file)
            file_hash = compute_md5(file_path)
            
            is_duplicate = False
            duplicate_of = None
            
            if file_hash in seen_hashes:
                is_duplicate = True
                duplicate_of = seen_hashes[file_hash]
            else:
                seen_hashes[file_hash] = file_path

            file_data = {
                "file_path": file_path,
                "file_name": file,
                "file_size_bytes": os.path.getsize(file_path),
                "md5_hash": file_hash,
                "is_duplicate": is_duplicate,
                "duplicate_of": duplicate_of
            }
            
            current_batch.append(file_data)
            
            if len(current_batch) >= batch_size:
                batches.append(current_batch)
                current_batch = []

    if current_batch:
        batches.append(current_batch)
        
    return batches
