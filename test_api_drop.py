import os
import asyncio
from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv("backend/.env")

async def test_live():
    client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    config = types.LiveConnectConfig(
        response_modalities=[types.Modality.AUDIO],
        speech_config=types.SpeechConfig(
            voice_config=types.VoiceConfig(
                prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")
            )
        )
    )
    
    print("Connecting...")
    async with client.aio.live.connect(model="gemini-2.5-flash-native-audio-latest", config=config) as session:
        print("Connected.")
        
        await session.send_client_content(
            turns=types.Content(role="user", parts=[types.Part.from_text(text="Hello, how are you?")]),
            turn_complete=True
        )
        print("Sent frame 1.")
        
        async for resp in session.receive():
            if resp.server_content and resp.server_content.turn_complete:
                print("Turn 1 complete.")
                break
                
        # Send text again
        await session.send_client_content(
            turns=types.Content(role="user", parts=[types.Part.from_text(text="What is 2+2?")]),
            turn_complete=True
        )
        print("Sent frame 2 (text only).")
        
        async for resp in session.receive():
            if resp.server_content and resp.server_content.turn_complete:
                print("Turn 2 complete.")
                break
                
    print("Done.")

asyncio.run(test_live())
