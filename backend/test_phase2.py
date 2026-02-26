import os
import asyncio
from dotenv import load_dotenv

try:
    from google import genai
    from google.genai import types
except ImportError:
    pass

load_dotenv()

async def main():
    api_key = os.environ.get("GEMINI_API_KEY")
    client = genai.Client(api_key=api_key)

    # Use flash native audio model
    model = "gemini-2.5-flash-native-audio-latest"

    prompt = "Say 'Hello, this is a test of the standard generateContent API returning audio.' Out loud."

    config = types.GenerateContentConfig(
        response_modalities=["AUDIO"],
        system_instruction="You are a helpful assistant.",
    )

    print("Generating...")
    try:
        response = client.models.generate_content(
            model=model,
            contents=prompt,
            config=config
        )
        print("Success!")
        audio_found = False
        if response.candidates and response.candidates[0].content.parts:
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.mime_type.startswith("audio/"):
                    audio_found = True
                    print(f"Found audio part length: {len(part.inline_data.data)}")
        if not audio_found:
             print("No audio found in parts:", response.text if response.text else response)
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
