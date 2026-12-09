
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai


# Locate the main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load private environment variables
load_dotenv(BASE_DIR / ".env")

# Application configuration
APP_NAME = os.getenv("APP_NAME", "NAVIX")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

# Retrieve API key without exposing it
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")


def get_gemini_client():
    """Create and return an authenticated Gemini client."""

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "Gemini API key is missing. Check your .env file."
        )

    if GEMINI_API_KEY == "paste_your_new_api_key_here":
        raise RuntimeError(
            "Replace the placeholder in your .env file."
        )

    return genai.Client(api_key=GEMINI_API_KEY)
