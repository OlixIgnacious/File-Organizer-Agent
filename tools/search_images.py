import sqlite3
import numpy as np
from typing import List, Dict, Any
from vertexai.language_models import TextEmbeddingModel

def embed_query(query: str) -> np.ndarray:
    """Generates an embedding for a search query using Vertex AI."""
    model = TextEmbeddingModel.from_pretrained("text-embedding-004")
    embeddings = model.get_embeddings([query])
    return np.array(embeddings[0].values, dtype=np.float32)

def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Computes the cosine similarity between two vectors."""
    dot_product = np.dot(a, b)
    norm_a = np.linalg.norm(a)
    norm_b = np.linalg.norm(b)
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return float(dot_product / (norm_a * norm_b))

def search_images(query: str, db_path: str = "agent_data.db", top_k: int = 5) -> List[Dict[str, Any]]:
    """
    Searches for images matching the natural language query using cosine similarity.
    Returns ranked file paths and metadata.
    """
    query_embedding = embed_query(query)
    
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        SELECT file_path, category, quality_score, description, embedding 
        FROM file_intelligence
    ''')
    
    results = []
    for row in cursor.fetchall():
        file_path, category, quality_score, description, embedding_blob = row
        # Deserialize numpy array from BLOB
        embedding = np.frombuffer(embedding_blob, dtype=np.float32)
        
        sim = cosine_similarity(query_embedding, embedding)
        results.append({
            "file_path": file_path,
            "category": category,
            "quality_score": quality_score,
            "description": description,
            "similarity_score": sim
        })
        
    conn.close()
    
    # Sort by similarity score descending
    results.sort(key=lambda x: x["similarity_score"], reverse=True)
    return results[:top_k]
