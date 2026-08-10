import os
from dotenv import load_dotenv

# Load environment variables from a .env file
load_dotenv()

# AI Configurations
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Fallback mode flag: If no API key is present, we simulate AI explanations
# so the system remains fully interactive for offline testing and demos.
MOCK_AI_MODE = not bool(GEMINI_API_KEY)
