from __future__ import annotations
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
import asyncio

from adk import BidiStreamingAgent

app = FastAPI(title="Omnicast Backend Streaming Hub")
app.mount("/static", StaticFiles(directory="static"), name="static")

active_websockets: list[WebSocket] = []

# Single connection enforcement — only one client at a time
_current_agent: BidiStreamingAgent | None = None

@app.get("/")
async def root():
    return HTMLResponse("<h1>Omnicast Backend Streaming Hub</h1>")

@app.websocket("/stream")
async def websocket_stream(websocket: WebSocket):
    global _current_agent
    
    # Close any existing connection first
    if _current_agent:
        print("[MAIN] Stopping previous agent (new connection incoming)")
        _current_agent.stop()
        _current_agent = None
    
    # Close any stale websockets
    for old_ws in list(active_websockets):
        try:
            await old_ws.close()
        except Exception:
            pass
    active_websockets.clear()
    
    await websocket.accept()
    active_websockets.append(websocket)
    print(f"[MAIN] WebSocket connected. Total: {len(active_websockets)}")
    
    agent = BidiStreamingAgent(model="gemini-2.5-flash-native-audio-latest")
    _current_agent = agent
    await agent.start()
    
    async def downlink_task():
        """Sends audio + sync signals to frontend."""
        try:
            async for data in agent.stream_responses():
                if isinstance(data, bytes):
                    if data == b"[SYNC]":
                        await websocket.send_text("[SYNC]")
                    elif data.startswith(b"[ERROR]"):
                        await websocket.send_text(data.decode(errors="ignore"))
                    else:
                        await websocket.send_bytes(data)
            print("[MAIN] Stream ended.")
        except asyncio.CancelledError:
            pass
        except Exception as e:
            import traceback
            traceback.print_exc()
            try:
                await websocket.send_text(f"[ERROR] {e}")
            except:
                pass
            
    downlink = asyncio.create_task(downlink_task())
    
    try:
        while True:
            data = await websocket.receive_text()
            await agent.queue.push(data)
    except WebSocketDisconnect:
        print("[MAIN] WebSocket disconnected.")
    finally:
        agent.stop()
        _current_agent = None
        if websocket in active_websockets:
            active_websockets.remove(websocket)
        downlink.cancel()
