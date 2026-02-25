import asyncio
import websockets

async def test():
    try:
        async with websockets.connect("ws://localhost:8000/stream") as ws:
            print("Connected!")
            await ws.send("test_frame")
            print("Sent test frame")
            res = await asyncio.wait_for(ws.recv(), timeout=2.0)
            print("Received:", res)
    except Exception as e:
        print("Error:", e)

asyncio.run(test())
