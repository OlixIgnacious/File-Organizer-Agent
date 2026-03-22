import json
import logging
from typing import Any, Dict, Optional

import vertexai
from vertexai.generative_models import GenerativeModel, Part, GenerationConfig

logger = logging.getLogger(__name__)

# Approximate pricing for Gemini 1.5 Flash (per 1M tokens)
PRICING_1_5_FLASH = {
    "input_per_token": 0.075 / 1_000_000,
    "output_per_token": 0.30 / 1_000_000,
}

class CostTracker:
    """Tracks token usage and cost for Gemini API calls."""
    def __init__(self):
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.total_cost = 0.0

    def add_usage(self, input_tokens: int, output_tokens: int):
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        cost = (input_tokens * PRICING_1_5_FLASH["input_per_token"]) + \
               (output_tokens * PRICING_1_5_FLASH["output_per_token"])
        self.total_cost += cost

    def get_summary(self) -> Dict[str, Any]:
        """Returns the current cost session summary."""
        return {
            "input_tokens": self.total_input_tokens,
            "output_tokens": self.total_output_tokens,
            "total_cost_usd": round(self.total_cost, 6)
        }

class GeminiClient:
    """Wrapper for Google Vertex AI Gemini model handling JSON generation and cost tracking."""
    def __init__(self, project_id: Optional[str] = None, location: str = "us-central1", model_name: Optional[str] = None):
        import os
        # Auto-detects project from environment if not provided
        vertexai.init(project=project_id, location=location)
        
        if not model_name:
            model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash-001")
            
        self.model = GenerativeModel(model_name)
        self.cost_tracker = CostTracker()

    def generate_json(self, prompt: str, image_bytes: Optional[bytes] = None, mime_type: str = "image/jpeg", 
                      schema: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Calls Gemini 1.5 Flash, enforcing JSON output. 
        Supports multimodal (image + text) if image_bytes is provided.
        """
        contents = []
        if image_bytes:
            contents.append(Part.from_data(data=image_bytes, mime_type=mime_type))
        contents.append(prompt)

        # Enforce JSON output. Modern Vertex AI SDK allows passing schema via response_schema.
        kwargs = {"response_mime_type": "application/json"}
        if schema:
            kwargs["response_schema"] = schema
            
        generation_config = GenerationConfig(**kwargs)
        
        try:
            response = self.model.generate_content(
                contents,
                generation_config=generation_config
            )
            
            # Track Usage
            usage = response.usage_metadata
            if usage:
                self.cost_tracker.add_usage(
                    input_tokens=usage.prompt_token_count,
                    output_tokens=usage.candidates_token_count
                )

            # Return parsed JSON
            return json.loads(response.text)
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON from Gemini. Raw text: {response.text}")
            raise ValueError("Invalid JSON received from Gemini model") from e
        except Exception as e:
            logger.error(f"Error calling Gemini API: {e}")
            raise

# Singleton instance can be initialized and reused by the tools
# gemini_client = GeminiClient(project_id="your-project-id")
