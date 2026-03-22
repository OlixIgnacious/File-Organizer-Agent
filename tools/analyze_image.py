import os
from typing import Any, Dict
from services.gemini_client import GeminiClient

def analyze_image(image_path: str, gemini_client: GeminiClient) -> Dict[str, Any]:
    """
    Analyzes an image using Gemini multimodality to categorize and assess it.
    Enforces a strict JSON output schema.
    Returns:
     {
       "category": string,
       "sub_category": string,
       "quality_score": float,
       "description": string
     }
    """
    if not os.path.exists(image_path):
        raise FileNotFoundError(f"Image not found at {image_path}")

    with open(image_path, "rb") as f:
        image_bytes = f.read()

    # Determine MIME type roughly from extension
    ext = image_path.split('.')[-1].lower()
    mime_type = "image/jpeg" # default
    if ext == "png":
        mime_type = "image/png"
    elif ext == "webp":
        mime_type = "image/webp"

    prompt = """
    Analyze this image and provide metadata for organization.
    Determine its category (e.g., 'document', 'meme', 'screenshot', 'photo', 'junk'),
    a sub_category, a quality_score from 0.0 to 1.0 (where 0 is blurry/unusable and 1 is crisp/excellent),
    and a short description.
    """

    # Schema definition for structured output
    schema = {
        "type": "object",
        "properties": {
            "category": {"type": "string", "description": "The general category, e.g. document, meme, junk, photo"},
            "sub_category": {"type": "string", "description": "More specific classification"},
            "quality_score": {"type": "number", "description": "Score 0.0 to 1.0 reflecting image clarity and usefulness"},
            "description": {"type": "string", "description": "A concise description of the contents"}
        },
        "required": ["category", "sub_category", "quality_score", "description"]
    }

    result = gemini_client.generate_json(
        prompt=prompt,
        image_bytes=image_bytes,
        mime_type=mime_type,
        schema=schema
    )

    return result
