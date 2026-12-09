
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
import streamlit as st


# Locate the main project directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Load local environment variables
load_dotenv(BASE_DIR / ".env")


# Read configuration from local environment or Streamlit Secrets
def get_setting(key, default=None):
    value = os.getenv(key)

    if value:
        return value

    try:
        return st.secrets.get(key, default)
    except Exception:
        return default


# Application configuration
APP_NAME = get_setting("APP_NAME", "NAVIX")
GEMINI_MODEL = get_setting("GEMINI_MODEL", "gemini-2.5-flash")

# Retrieve API key without exposing it
GEMINI_API_KEY = get_setting("GEMINI_API_KEY")


def get_gemini_client():
    """Create and return an authenticated Gemini client."""

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "Gemini API key is missing. Check your environment or Streamlit Secrets."
        )

    if GEMINI_API_KEY == "paste_your_new_api_key_here":
        raise RuntimeError(
            "Replace the placeholder with your actual Gemini API key."
        )

    return genai.Client(api_key=GEMINI_API_KEY)
