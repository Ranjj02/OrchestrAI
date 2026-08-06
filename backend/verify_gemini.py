import asyncio
import os
from dotenv import load_dotenv

# Load environment variables from backend/.env if present
load_dotenv()

from app.services import gemini_service


async def main():
    """
    Temporary verification script for testing GeminiService with a live Gemini API key.
    """
    api_key = os.getenv("GEMINI_API_KEY")
    model_name = os.getenv("MODEL_NAME", "gemini-2.5-flash")

    print(f"=== GeminiService Verification ===")
    print(f"Model Name: {model_name}")

    if not api_key:
        print("[WARNING] GEMINI_API_KEY is not set in environment or backend/.env file.")
        print("Please configure GEMINI_API_KEY before running.\n")
    else:
        print(f"GEMINI_API_KEY detected (Length: {len(api_key)} chars).")

    prompt = "Say hello in one sentence."
    print(f"Prompt: '{prompt}'")
    print("Sending request to Gemini API...\n")

    try:
        response = await gemini_service.generate_response(prompt)
        print("[SUCCESS] Gemini Response:")
        print(f"\"{response.strip()}\"")
    except Exception as e:
        print(f"[ERROR] GeminiService execution failed:\n{e}")


if __name__ == "__main__":
    asyncio.run(main())
