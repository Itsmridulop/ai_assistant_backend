import os, logging, asyncio, json, re
import google.generativeai as genai

from livekit.rtc import  DataPacket, Room
from livekit.api import AccessToken, VideoGrants
from dotenv import load_dotenv
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()

LIVEKIT_URL = os.getenv("LIVEKIT_URL")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET")
ROOM_NAME = os.getenv("ROOM_NAME")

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


async def main():
    token = AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
    token.identity = "agent"
    token.ttl = timedelta(hours=1)
    token.with_grants(VideoGrants(room_join=True, room=ROOM_NAME))
    jwt = token.to_jwt()

    room = Room()
    await room.connect(LIVEKIT_URL, jwt)
    logging.info(f"Agent joined room: {ROOM_NAME}")

    def on_data(packet: DataPacket):
        try:
            msg = packet.data.decode()
            topic = packet.topic
            logging.info(f"Received message: {msg}, topic={topic}")
            asyncio.create_task(handle_message(msg, room))
        except Exception as e:
            logging.error(f"Error decoding packet: {e}")

    room.on("data_received", on_data)


    while True:
        await asyncio.sleep(1)

async def handle_message(msg: str, room: Room):
    """Runs asynchronously but is triggered from sync callback"""
    result = await process_message(msg)
    logging.info(f"Processed result: {result}")
    await room.local_participant.publish_data(
        json.dumps(result).encode(),
        topic="command-response"
    )

if __name__ == "__main__":
    asyncio.run(main())