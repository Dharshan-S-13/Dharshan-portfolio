import os
from dotenv import load_dotenv

# Load environment variables from a .env file
load_dotenv()

# --- Supabase Configuration ---
SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")

# --- Google Gemini AI Configuration ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Fallback mode flag: If no Gemini API key is present, we simulate AI explanations
# so the system remains fully interactive for offline testing and demos.
MOCK_AI_MODE = not bool(GEMINI_API_KEY)

# Validate Supabase credentials on startup
if not SUPABASE_URL or not SUPABASE_KEY:
    import warnings
    warnings.warn(
        "SUPABASE_URL and/or SUPABASE_KEY are not set. "
        "Copy .env.example to .env and fill in your Supabase credentials.",
        RuntimeWarning,
        stacklevel=2
    )
