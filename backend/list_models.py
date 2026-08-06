import os
from google import genai
from dotenv import load_dotenv

# Load environment variables from backend/.env if present
load_dotenv()


def main():
    """
    Temporary script to list all models available for the configured Google AI Studio API key.
    """
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        print("⚠️ GEMINI_API_KEY is not set in your environment or backend/.env file.")
        print("Please configure GEMINI_API_KEY first.\n")
        return

    print(f"Connecting to Google Gen AI API with API key (Length: {len(api_key)} chars)...\n")
    print("Available Models:")
    print("-" * 50)

    try:
        client = genai.Client(api_key=api_key)
        models = client.models.list()
        count = 0
        for m in models:
            # Strip 'models/' prefix for cleaner display if present
            model_id = m.name.replace("models/", "") if hasattr(m, "name") and m.name else str(m)
            print(f"- {model_id}")
            count += 1
        print("-" * 50)
        print(f"Total available models: {count}")
    except Exception as e:
        print(f"❌ Failed to list models: {e}")


if __name__ == "__main__":
    main()
