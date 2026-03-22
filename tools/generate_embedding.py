import sqlite3
import numpy as np
from typing import List
from vertexai.language_models import TextEmbeddingInput, TextEmbeddingModel

def init_db(db_path: str = "agent_data.db") -> sqlite3.Connection:
    """Initializes SQLite database for storing file metadata and embeddings."""
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS file_intelligence (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            file_path TEXT UNIQUE,
            md5_hash TEXT,
            category TEXT,
            quality_score REAL,
            description TEXT,
            embedding BLOB
        )
    ''')
    conn.commit()
    return conn

def embed_text(text: str) -> np.ndarray:
    """Generates a text embedding using Vertex AI text-embedding-004 model."""
    model = TextEmbeddingModel.from_pretrained("text-embedding-004")
    embeddings = model.get_embeddings([text])
    return np.array(embeddings[0].values, dtype=np.float32)

def store_embedding(conn: sqlite3.Connection, file_path: str, md5_hash: str, 
                    category: str, quality_score: float, description: str, embedding: np.ndarray):
    """Stores the image metadata and its numpy embedding array (BLOB) into SQLite."""
    cursor = conn.cursor()
    embedding_blob = embedding.tobytes()
    
    cursor.execute('''
        INSERT OR REPLACE INTO file_intelligence 
        (file_path, md5_hash, category, quality_score, description, embedding)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (file_path, md5_hash, category, quality_score, description, embedding_blob))
    
    conn.commit()
