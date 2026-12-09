
from modules.config import get_gemini_client, GEMINI_MODEL

print("\nConnecting to Gemini...")

try:
    client = get_gemini_client()

    response = client.models.generate_content(
        model=GEMINI_MODEL,
        contents="Introduce yourself briefly. We are testing the Gemini connection for LegacyLink AI."
    )

    print("\nGemini connection successful!")
    print("\nGemini response:")
    print(response.text)

except Exception as error:
    print("\nGemini connection failed.")
    print("Error:", str(error))
