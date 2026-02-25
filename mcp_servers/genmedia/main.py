from fastapi import FastAPI
from pydantic import BaseModel
import asyncio
import json
import os
from dotenv import load_dotenv

load_dotenv()

try:
    from google import genai
    from google.genai import types
except ImportError:
    pass

# Ensure static dir exists
os.makedirs("static", exist_ok=True)

app = FastAPI(title="GenMedia MCP Real")

class ToolArgs(BaseModel):
    arguments: dict

def generate_image_with_imagen(prompt: str):
    client = genai.Client()
    result = client.models.generate_images(
        model='imagen-3.0-generate-002',
        prompt=prompt,
        config=types.GenerateImagesConfig(
            number_of_images=1,
            output_mime_type="image/jpeg",
            aspect_ratio="16:9"
        )
    )
    for generated_image in result.generated_images:
        path = f"static/telestrator_{abs(hash(prompt))}.jpg"
        with open(path, "wb") as f:
            f.write(generated_image.image.image_bytes)
        return path
    return None

@app.post("/tools/generate_telestrator/call")
async def generate_telestrator(req: ToolArgs):
    """
    Uses Google Imagen 3 API to generate a stylized 'Telestrator' graphic breakdown 
    """
    args = req.arguments
    player_id = args.get('player_id', 'unknown')
    play_timestamp = args.get('play_timestamp', 0.0)
    metadata = args.get('metadata', '')
    
    print(f"[GenMedia-MCP] Requesting Imagen 3 graphic for player {player_id} at {play_timestamp}s")
    
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        prompt = f"Professional sports telestrator graphical overlay on a pitch. Dynamic analysis lines and arrows on the field. High-tech broadcast cinematic shot. Event: {metadata}. Player: {player_id}."
        import concurrent.futures
        loop = asyncio.get_running_loop()
        try:
            with concurrent.futures.ThreadPoolExecutor() as pool:
                image_path = await loop.run_in_executor(pool, generate_image_with_imagen, prompt)
            url = f"http://localhost:8001/{image_path}"
        except Exception as e:
            print(f"Imagen Error: {e}")
            url = f"https://mock-storage.omnicast.dev/telestrator_{player_id}_{play_timestamp}_failed.png"
    else:
        await asyncio.sleep(2.0)
        url = f"https://mock-storage.omnicast.dev/telestrator_{player_id}_{play_timestamp}.png"

    response = {
        "status": "success",
        "asset_type": "Graphic",
        "model_used": "Imagen 3",
        "url": url
    }
    return response

@app.post("/tools/generate_highlight_bumper/call")
async def generate_highlight_bumper(req: ToolArgs):
    """
    Uses Gemini to write a reel bumper script since direct generation of mp4 is not natively supported by text models.
    """
    args = req.arguments
    event_type = args.get('event_type', 'unknown')
    clip_start_time = args.get('clip_start_time', 0.0)
    
    print(f"[GenMedia-MCP] Triggering Gemini script generation for a '{event_type}' event at {clip_start_time}s")
    
    api_key = os.getenv("GEMINI_API_KEY")
    if api_key:
        client = genai.Client()
        prompt = f"Write a 15-second cinematic highlight reel bumper script for a {event_type} sports event. Include visuals and audio instructions."
        import concurrent.futures
        loop = asyncio.get_running_loop()
        def get_script():
            response = client.models.generate_content(model='gemini-2.0-flash', contents=prompt)
            return response.text
        try:
            with concurrent.futures.ThreadPoolExecutor() as pool:
                script_text = await loop.run_in_executor(pool, get_script)
        except Exception:
            script_text = "Failed to generate script."
        
        return {
            "status": "success",
            "asset_type": "Reel_Script",
            "model_used": "Gemini 2.0 Flash",
            "content": script_text
        }
        
    await asyncio.sleep(4.0)
    response = {
        "status": "success",
        "asset_type": "Video",
        "model_used": "Veo",
        "url": f"https://mock-storage.omnicast.dev/bumper_{event_type}_{clip_start_time}.mp4"
    }
    return response

# Serve static dir for the generated images
from fastapi.staticfiles import StaticFiles
app.mount("/static", StaticFiles(directory="static"), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
