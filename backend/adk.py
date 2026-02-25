import os
import asyncio
import base64
from typing import Callable, Any
from dotenv import load_dotenv

try:
    from google import genai
    from google.genai import types
except ImportError:
    pass

load_dotenv()

SYSTEM_PROMPT = """You are Mike, a live play-by-play sports broadcaster.

CRITICAL INSTRUCTION: You are receiving an unbroken, CONTINUOUS live video stream. You must observe the game and provide fluid, ongoing play-by-play audio without waiting for prompts.
NEVER use internal monologue. NEVER use think blocks. NEVER use markdown. NEVER output text like "**Analyzing the play**".

Do NOT repeat your introduction. Do NOT say "Here we go". Just keep calling the action as it organically unfolds.
Keep it energetic, continuous, and purely spoken conversational English. No formatting whatsoever."""


class LiveRequestQueue:
    """Keeps only the latest frame. Old frames are dropped."""
    def __init__(self):
        self._frame = None
        self._event = asyncio.Event()

    async def push(self, frame: Any):
        self._frame = frame
        self._event.set()

    async def get(self):
        await self._event.wait()
        self._event.clear()
        return self._frame


class BidiStreamingAgent:
    def __init__(self, model: str):
        self.model = model
        self.queue = LiveRequestQueue()
        self.after_tool_callback = None
        self.stopped = False
        
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print("WARNING: GEMINI_API_KEY not found.")
        self.client = genai.Client(api_key=api_key) if api_key else None

    def set_after_tool_callback(self, callback: Callable):
        self.after_tool_callback = callback

    async def start(self):
        self.set_after_tool_callback(self._default_tool_router)
        self.stopped = False
        print("Agent started.")

    def stop(self):
        self.stopped = True
        print("Agent stopped.")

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
        """Extract raw JPEG bytes from base64 data URL or raw bytes."""
        if isinstance(frame, str):
            if "," in frame:
                return base64.b64decode(frame.split(",")[1])
            return frame.encode()
        return frame

    async def stream_responses(self):
        """
        Single-voice commentary pipeline:
        
        1. Connect with Charon voice + ContextWindowCompression
        2. Send frame via send_client_content → wait for TURN_COMPLETE
        3. Only then send the next frame
        4. One frame in flight at a time = one voice, no overlap
        5. ContextWindowCompression = unlimited session duration
        """
        if not self.client:
            raise ValueError("GEMINI_API_KEY is missing.")

        output_queue = asyncio.Queue()
        first_sync_sent = False

        async def run_session():
            nonlocal first_sync_sent

            config = types.LiveConnectConfig(
                response_modalities=[types.Modality.AUDIO],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name="Charon"
                        )
                    )
                ),
                context_window_compression=types.ContextWindowCompressionConfig(
                    sliding_window=types.SlidingWindow(target_tokens=2000),
                    trigger_tokens=12000,
                ),
                session_resumption=types.SessionResumptionConfig(),
                system_instruction=types.Content(parts=[
                    types.Part.from_text(text=SYSTEM_PROMPT)
                ]),
            )

            print("[GEMINI] Connecting...")
            async with self.client.aio.live.connect(model=self.model, config=config) as session:
                print("[GEMINI] Connected!")

                session_error = asyncio.Event()
                total_audio = 0
                frame_count = 0

                async def send_frames():
                    nonlocal frame_count
                    try:
                        while not self.stopped and not session_error.is_set():
                            # 1. Get latest frame
                            try:
                                frame = await asyncio.wait_for(self.queue.get(), timeout=2.0)
                            except asyncio.TimeoutError:
                                continue

                            raw = self._decode_frame(frame)
                            frame_count += 1

                            # Stream Raw Media Natively (No Turns)
                            try:
                                await session.send_realtime_input(
                                    media=types.Blob(
                                        data=raw,
                                        mime_type="image/jpeg"
                                    )
                                )
                                print(f"[SEND] Frame #{frame_count} streamed natively")
                                
                                # Only after the 1st frame is sent, trigger the kickoff prompt 
                                # so it generates audio *based* on the frame, providing correct SYNC delay
                                if frame_count == 1:
                                    asyncio.create_task(
                                        session.send_client_content(
                                            turns=types.Content(role="user", parts=[
                                                types.Part.from_text(text="The game is LIVE! Start calling the play-by-play.")
                                            ]),
                                            turn_complete=True
                                        )
                                    )
                            except Exception as e:
                                print(f"[SEND] Error streaming media: {e}")
                                session_error.set()
                                break

                    except asyncio.CancelledError:
                        pass
                    print(f"[SEND] Done ({frame_count} frames)")

                async def receive_audio():
                    nonlocal total_audio, first_sync_sent
                    turn_chunks = 0
                    try:
                        async for resp in session.receive():
                            if self.stopped or session_error.is_set():
                                break

                            if resp.server_content and resp.server_content.model_turn:
                                for part in resp.server_content.model_turn.parts:
                                    if part.text:
                                        print(f"[GEMINI TEXT] {part.text.strip()}")
                                    
                                    if part.inline_data and part.inline_data.data:
                                        total_audio += 1
                                        turn_chunks += 1

                                        # Send SYNC on very first audio
                                        if not first_sync_sent:
                                            first_sync_sent = True
                                            await output_queue.put(b"[SYNC]")
                                            print("[RECV] >> SYNC")

                                        await output_queue.put(part.inline_data.data)

                            # Allow streaming to continue silently
                            if resp.server_content and resp.server_content.turn_complete:
                                print(f"[RECV] Turn done ({turn_chunks} chunks) | Total: {total_audio}")
                                turn_chunks = 0

                    except asyncio.CancelledError:
                        pass
                    except Exception as e:
                        print(f"[RECV] Error: {e}")
                        session_error.set()
                    print(f"[RECV] Done ({total_audio} total chunks)")

                async def text_pinger():
                    try:
                        while not self.stopped and not session_error.is_set():
                            await asyncio.sleep(5.0)
                            if self.stopped or session_error.is_set():
                                break
                            
                            try:
                                await session.send_client_content(
                                    turns=types.Content(role="user", parts=[
                                        types.Part.from_text(text="Keep calling the play fluidly.")
                                    ]),
                                    turn_complete=True
                                )
                                print("[SEND] Text prober VAD triggered")
                            except Exception as e:
                                print(f"[SEND] Text prober error: {e}")
                                session_error.set()
                                break
                    except asyncio.CancelledError:
                        pass
                    print("[SEND] Prober done")

                sender = asyncio.create_task(send_frames())
                receiver = asyncio.create_task(receive_audio())
                pinger = asyncio.create_task(text_pinger())

                # Wait for any task to finish (error or stop)
                done_tasks = await asyncio.wait(
                    [sender, receiver, pinger],
                    return_when=asyncio.FIRST_COMPLETED
                )
                # Cancel the others
                sender.cancel()
                receiver.cancel()
                pinger.cancel()
                await asyncio.gather(sender, receiver, pinger, return_exceptions=True)

            print("[GEMINI] Session closed")

        # Session loop — seamlessly reconnects if Google drops the stream
        async def session_loop():
            while not self.stopped:
                try:
                    await run_session()
                    if self.stopped:
                        break
                    print("[LOOP] Session stream ended. Reconnecting seamlessly...")
                    await asyncio.sleep(0.1)
                except Exception as e:
                    if self.stopped:
                        break
                    import traceback
                    traceback.print_exc()
                    await output_queue.put(f"[ERROR] {e}".encode())
                    print("[LOOP] Reconnecting in 1s (error recovery)...")
                    await asyncio.sleep(1.0)

        loop_task = asyncio.create_task(session_loop())
        try:
            while True:
                data = await output_queue.get()
                yield data
        finally:
            self.stopped = True
            loop_task.cancel()
            try:
                await loop_task
            except asyncio.CancelledError:
                pass
