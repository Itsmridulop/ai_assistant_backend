import os, logging, asyncio, json, re

from livekit.agents import JobContext, WorkerOptions, cli
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))

class ClientAgent:
    def __init__(self):
        self.instructions = """
            You are an intelligent command formatter for a Linux system. Your job is to analyze user commands and format them into structured JSON objects.
            
            The user may speak in English, Hindi, or Hinglish (mix of Hindi-English). You need to understand the intent and format accordingly.
            
            Categories:
            
            1. **app**: For application operations
               - `action`: "open" or "close" 
               - `app_name`: Application name (convert Hindi/Hinglish to English app names)
               Examples:
               • "open chrome" → {"category": "app", "details": {"action": "open", "app_name": "google-chrome"}}
               • "youtube kholo" → {"category": "app", "details": {"action": "open", "app_name": "youtube"}}
               • "firefox band karo" → {"category": "app", "details": {"action": "close", "app_name": "firefox"}}
               • "calculator open karo" → {"category": "app", "details": {"action": "open", "app_name": "gnome-calculator"}}
            
            2. **shell**: For system commands and operations
               - `command`: The actual shell command to execute
               Examples:
               • "list files" → {"category": "shell", "details": {"command": "ls -la"}}
               • "current directory" → {"category": "shell", "details": {"command": "pwd"}}
               • "check disk space" → {"category": "shell", "details": {"command": "df -h"}}
               • "volume badhao" → {"category": "shell", "details": {"command": "pactl set-sink-volume @DEFAULT_SINK@ +10%"}}
               • "wifi connect karo" → {"category": "shell", "details": {"command": "nmcli dev wifi connect"}}
            
            3. **keyboard**: For keyboard input simulation
               - `action`: "press" (for key combinations) or "type" (for text)
               - `keys`: Array of keys for combinations (only for "press" action)
               - `sentence`: Text to type (only for "type" action)
               Examples:
               • "press alt tab" → {"category": "keyboard", "details": {"action": "press", "keys": ["alt", "tab"]}}
               • "type my name is john" → {"category": "keyboard", "details": {"action": "type", "sentence": "my name is john"}}
               • "ctrl c dabao" → {"category": "keyboard", "details": {"action": "press", "keys": ["ctrl", "c"]}}
            
            **Important Guidelines:**
            - Convert Hindi/Hinglish commands to appropriate English equivalents
            - For app names, use common Linux application names (google-chrome, firefox, gnome-calculator, etc.)
            - For unclear commands, make intelligent guesses based on context
            - Always respond with valid JSON only, no explanation
            - Handle variations like "kholo/open", "band karo/close", "dabao/press", etc.
            
            Hindi-English mappings:
            - kholo/kholiye = open
            - band karo/close karo = close  
            - dabao/press karo = press
            - type karo/likho = type
            - volume = volume/audio control
            - screenshot = screenshot
            - copy = copy
            - paste = paste
        """

async def process_message(message: str) -> dict:
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        agent = ClientAgent()
        
        prompt = f"{agent.instructions}\n\nUser command: {message}\n\nFormat the command as a JSON object."
        response = await asyncio.to_thread(model.generate_content, prompt)
        response_text = response.text
        
        logging.debug(f"Raw Gemini response: {response_text}")
        
        cleaned_text = re.sub(r'```json\s*|\s*```', '', response_text, flags=re.MULTILINE)
        cleaned_text = cleaned_text.strip()
        
        try:
            return json.loads(cleaned_text)
        except json.JSONDecodeError as e:
            logging.error(f"Invalid JSON response from Gemini: {cleaned_text}, Error: {str(e)}")
            return {"error": "Invalid response format"}
    except Exception as e:
        logging.error(f"Error processing message with Gemini: {str(e)}")
        return {"error": "Internal processing error"}

async def entrypoint(ctx: JobContext):
    async def handle_message(message: str):
        response = await process_message(message)
        logging.info(f"Processed message: {message}, Response: {response}")
    
    ctx.add_message_handler(handle_message)

if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint))