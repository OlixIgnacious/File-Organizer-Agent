from typing import Dict, Any
from services.gemini_client import GeminiClient

def get_cost_summary(gemini_client: GeminiClient) -> Dict[str, Any]:
    """
    Retrieves the global session cost summary from the provided Gemini client instance.
    """
    return gemini_client.cost_tracker.get_summary()

def format_cost_summary(gemini_client: GeminiClient) -> str:
    """Formats the summary dictionary into a readable text string."""
    summary = get_cost_summary(gemini_client)
    input_tok = summary.get("input_tokens", 0)
    output_tok = summary.get("output_tokens", 0)
    cost = summary.get("total_cost_usd", 0.0)
    
    return (f"Session Cost Summary:\n"
            f"- Input Tokens: {input_tok}\n"
            f"- Output Tokens: {output_tok}\n"
            f"- Total Cost (USD): ${cost:.6f}")
