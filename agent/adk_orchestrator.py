import os
from typing import Dict, Any, List
import vertexai
from vertexai.generative_models import GenerativeModel, Tool, FunctionDeclaration, Part

# Import our underlying core logic
from tools.scan_directory import scan_directory
from tools.move_files import move_files

# Define Vertex AI native tools (The Google "Agent Development" Native approach)
scan_tool_decl = FunctionDeclaration(
    name="scan_directory",
    description="Scans a given local directory recursively and returns batched metadata of files including md5 hashing and duplicate detection. This should ALWAYS be called before analyzing or moving files.",
    parameters={
        "type": "object",
        "properties": {
            "directory_path": {
                "type": "string",
                "description": "The local directory path to scan. Default is '../mock_messy_folder' locally."
            }
        },
        "required": ["directory_path"]
    }
)

move_tool_decl = FunctionDeclaration(
    name="move_files",
    description="Executes a plan to confidently move evaluated files into organized subfolders or Trash without deleting anything.",
    parameters={
        "type": "object",
        "properties": {
            "plan_actions": {
                "type": "array",
                "description": "List of dicts representing movement actions (e.g. {'file_path': '...', 'action': 'trash', 'category': 'junk'})",
            },
            "base_target_dir": {
                "type": "string",
                "description": "The base directory to move files into organized subfolders."
            }
        },
        "required": ["plan_actions"]
    }
)

# Initialize the Native Tool wrapper array
file_agent_tools = Tool(
    function_declarations=[scan_tool_decl, move_tool_decl]
)

class ADKFileIntelligenceAgent:
    """
    An alternative implementation demonstrating Google Vertex AI's native
    Tool-calling Agent framework directly delegating routing to the LLM.
    """
    def __init__(self, project_id: str = None, location: str = "us-central1"):
        vertexai.init(project=project_id, location=location)
        # Using Gemini Flash initialized natively with our Toolkit
        self.model = GenerativeModel(
            "gemini-1.5-flash-001",
            tools=[file_agent_tools]
        )
        self.chat = self.model.start_chat()

    def process_command(self, user_prompt: str) -> Dict[str, Any]:
        """
        Sends a natural language prompt to the ADK agent.
        The agent will autonomously decide whether to respond in plain text,
        or invoke one of its available functions.
        """
        response = self.chat.send_message(user_prompt)
        
        # Check if the model wants to seamlessly call a tool
        if response.candidates and response.candidates[0].function_calls:
            function_call = response.candidates[0].function_calls[0]
            func_name = function_call.name
            
            # Map native args into dictionary
            args = {key: value for key, value in function_call.args.items()}
            
            # We fulfill the model's call dynamically here
            if func_name == "scan_directory":
                # Fulfill tool manually and return value back to the ongoing chat context
                result = scan_directory(**args)
                tool_response = self.chat.send_message(
                    Part.from_function_response(
                        name=func_name,
                        response={"result": "Scan completed efficiently", "extracted_scans": result[0] if result else []} # limited view to fit token windows
                    )
                )
                return {"type": "action_executed", "action": func_name, "final_agent_response": tool_response.text}

            elif func_name == "move_files":
                result = move_files(**args)
                tool_response = self.chat.send_message(
                    Part.from_function_response(
                        name=func_name,
                        response={"result": f"Files successfully routed. System matched {len(result)} moves."}
                    )
                )
                return {"type": "action_executed", "action": func_name, "final_agent_response": tool_response.text}
                
        # If no tool was called, return the conversational text normally
        return {"type": "text", "response": response.text}
