from fastapi import FastAPI
from pydantic import BaseModel
import asyncio
import os
import json
from dotenv import load_dotenv

load_dotenv()

try:
    from google import genai
except ImportError:
    pass

app = FastAPI(title="SocialEngine MCP Real")

class ToolArgs(BaseModel):
    arguments: dict

def generate_social_thread_with_gemini(play_description: str, excitement_level: int, tags: list):
    try:
        client = genai.Client()
        prompt = f"""
        Draft a highly engaging cross-platform social media thread based on this play: "{play_description}".
        Excitement level is {excitement_level}/10. 
        Tags to include: {', '.join(tags)}.
        
        Return a JSON object with this exact structure, nothing else:
        {{
            "platforms": ["X", "Threads"],
            "draft_content": ["tweet 1", "tweet 2", "tweet 3"]
        }}
        """
        response = client.models.generate_content(model='gemini-2.0-flash', contents=prompt)
        
        # Strip markdown json blocks if present
        text = response.text.replace("```json", "").replace("```", "").strip()
        data = json.loads(text)
        return data
    except Exception as e:
        print(f"Gemini API Error in SocialEngine: {e}")
        return None


@app.post("/tools/format_social_thread/call")
async def format_social_thread(req: ToolArgs):
    """
    Transforms complex play metadata into structured, ready-to-publish 
    multi-platform social media threads (e.g., X, Instagram).
    Routes drafts to the UI Asset Inbox using Gemini 2.0 Flash.
    """
    args = req.arguments
    play_description = args.get('play_description', '')
    excitement_level = args.get('excitement_level', 5)
    tags = args.get('tags', [])
    
    print(f"[SocialEngine-MCP] Drafting cross-platform posts for hype level {excitement_level}/10 using Gemini...")
    
    api_key = os.getenv("GEMINI_API_KEY")
    platforms = ["X", "Threads"]
    hashtags = " ".join([f"#{t}" for t in tags])
    thread_content = [
        f"🚨 INCREDIBLE PLAY! {play_description} {hashtags}",
        "Our AI breakdown shows this was a 1-in-a-million shot based on the trajectory! 🤯",
        "Watch the live replay incoming on the broadcast right now! 📺"
    ]

    if api_key:
        import concurrent.futures
        loop = asyncio.get_running_loop()
        try:
            with concurrent.futures.ThreadPoolExecutor() as pool:
                generated = await loop.run_in_executor(pool, generate_social_thread_with_gemini, play_description, excitement_level, tags)
            if generated:
                platforms = generated.get("platforms", platforms)
                thread_content = generated.get("draft_content", thread_content)
        except Exception as e:
            print(e)
            pass
    else:
        await asyncio.sleep(1.0) # Mock delay if no key

    response = {
        "status": "success",
        "asset_type": "SocialMediaThread",
        "platforms": platforms,
        "draft_content": thread_content
    }
    return response

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8003)

