import psycopg2
import os
from pathlib import Path
from dotenv import load_dotenv

env_path = Path(__file__).resolve().parent.parent / ".env"

load_dotenv(dotenv_path=env_path)

# DATABASE_URL = os.getenv("DATABASE_URL")
SUPABASE_URL = os.getenv("SUPABASE_URL")

print("String: ", SUPABASE_URL)

def get_connection():
    if not SUPABASE_URL:
        raise RuntimeError("DATABASE_URL is missing from .env")

    return psycopg2.connect(SUPABASE_URL, sslmode="require")


