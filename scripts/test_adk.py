import os
import sys
import asyncio

# Ensure project root is in sys.path
script_dir = os.path.dirname(os.path.abspath(__file__))
project_dir = os.path.dirname(script_dir)
if project_dir not in sys.path:
    sys.path.append(project_dir)

from agent import root_agent

async def main():
    print("Testing the Google ADK File Intelligence Agent Flow...\n")
    
    prompt = ("Please scan the local directory at '../mock_messy_folder'. "
              "Then formulate an action plan to keep useful photos and documents, "
              "and securely organize them or move memes to the trash. Execute the moves to organized_files.")
              
    print(f"USER: {prompt}\n")
    print("AGENT: Orchestrating ADK Actions...\n")
    
    try:
        # Run agent using Google ADK run API
        import logging
        logging.basicConfig(level=logging.ERROR) # Suppress excess HTTP logs 
        
        async for event_output in root_agent.run_async(prompt):
            # Just print the raw chunk text if available
            print(f"> {str(event_output)}")
            
    except Exception as e:
        import traceback
        traceback.print_exc()
        print(f"\nExecution Error Caught: {e}")
        
    finally:
        print("\nFlow Test Completed.")

if __name__ == "__main__":
    asyncio.run(main())
