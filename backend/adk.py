import os
import asyncio
import base64
from typing import Callable, Any
from collections import deque
from dotenv import load_dotenv

import edge_tts

try:
    from google import genai
    from google.genai import types
except ImportError:
    pass

load_dotenv()

SYSTEM_PROMPT = """You are an expert NFL play-by-play commentator. You are receiving a sequence of live video frames representing the last 3-4 seconds of gameplay at 4-5 fps. Tell me exactly what happened in this short video chunk. Provide exactly 1 energetic sentence of commentary. Lean heavily on the visual physical motion to inform your commentary. Do not use internal monologue. Do not format your output. Keep it purely spoken conversational English."""

class LiveRequestQueue:
    """Keeps all incoming frames for pulling in batches."""
    def __init__(self):
        self._frames = deque(maxlen=15)
        self._event = asyncio.Event()

    async def push(self, frame: Any):
        self._frames.append(frame)
        self._event.set()

    def get_batch(self):
        self._event.clear()
        batch = list(self._frames)
        self._frames.clear()
        return batch

class MicroBatchAgent:
    def __init__(self, model: str = "gemini-2.5-flash"):
        self.model = model
        self.queue = LiveRequestQueue()
        self.after_tool_callback = None
        self.stopped = False
        self.history = ""
        
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print("WARNING: GEMINI_API_KEY not found.")
        self.client = genai.Client(api_key=api_key) if api_key else None

    def set_after_tool_callback(self, callback: Callable):
        self.after_tool_callback = callback

    async def start(self):
        self.set_after_tool_callback(self._default_tool_router)
        self.stopped = False
        print("MicroBatchAgent started.")

    def stop(self):
        self.stopped = True
        print("MicroBatchAgent stopped.")

    async def _default_tool_router(self, tool_name: str, kwargs: dict):
        port_map = {
            "generate_telestrator": 8001,
            "generate_highlight_bumper": 8001,
            "format_social_thread": 8003
        }
        target_port = port_map.get(tool_name)
        if target_port:
            asyncio.create_task(self._dispatch_to_mcp(target_port, tool_name, kwargs))
            
    async def _dispatch_to_mcp(self, port: int, tool_name: str, kwargs: dict):
        try:
            import httpx
            url = f"http://localhost:{port}/tools/{tool_name}/call"
            async with httpx.AsyncClient() as client:
                response = await client.post(url, json={"arguments": kwargs}, timeout=15.0)
                if response.status_code == 200:
                    result = response.json()
                    from main import active_websockets
                    for ws in active_websockets:
                        try:
                            await ws.send_json({"type": "mcp_asset", "data": result})
                        except Exception:
                            pass
        except Exception as e:
            print(f"MCP Error: {e}")

    def _decode_frame(self, frame) -> bytes:
        """Extract raw JPEG bytes, downscale to max 768x768 to prevent token saturation."""
        raw_bytes = None
        if isinstance(frame, str):
            if "," in frame:
                raw_bytes = base64.b64decode(frame.split(",")[1])
            else:
                raw_bytes = frame.encode()
        elif isinstance(frame, bytes):
            raw_bytes = frame

        if not raw_bytes:
            return b""

        try:
            from PIL import Image
            import io
            img = Image.open(io.BytesIO(raw_bytes))
            if img.width > 768 or img.height > 768:
                img.thumbnail((768, 768), Image.Resampling.LANCZOS)
                out = io.BytesIO()
                img.save(out, format="JPEG")
                return out.getvalue()
        except Exception as e:
            pass

        return raw_bytes

    async def stream_responses(self):
        if not self.client:
            raise ValueError("GEMINI_API_KEY is missing.")

        voice = "en-US-ChristopherNeural"
        first_batch = True

        while not self.stopped:
            await asyncio.sleep(3.0) # Process batches every 3 seconds
            
            frames = self.queue.get_batch()
            if not frames:
                continue
                
            print(f"[BATCH] Processing {len(frames)} frames...")
            
            parts = [types.Part.from_text(text=SYSTEM_PROMPT)]
            
            if self.history:
                parts.append(types.Part.from_text(text=f"PREVIOUS COMMENTARY STORY SO FAR: {self.history}"))
            
            # Append images in order
            for f in frames:
                raw = self._decode_frame(f)
                if raw:
                    parts.append(
                        types.Part.from_bytes(
                            data=raw,
                            mime_type="image/jpeg"
                        )
                    )
            
            try:
                response = await self.client.aio.models.generate_content(
                    model=self.model,
                    contents=parts
                )
                text = response.text
                if not text:
                    continue
                    
                print(f"[LLM] {text}")
                
                self.history += " " + text
                
                # Truncate history to keep token count reasonable
                if len(self.history) > 1000:
                    self.history = self.history[-1000:]
                
                if first_batch:
                    yield b"[SYNC]"
                    first_batch = False

                tts = edge_tts.Communicate(text, voice, rate="+20%")
                mp3_bytes = b""
                async for chunk in tts.stream():
                    if chunk["type"] == "audio":
                        mp3_bytes += chunk["data"]
                
                if mp3_bytes:
                    yield mp3_bytes

            except Exception as e:
                import traceback
                traceback.print_exc()
                print(f"[BATCH ERROR] {e}")
