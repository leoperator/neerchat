import os
from sqlalchemy import create_engine
from langchain_community.utilities import SQLDatabase
from dotenv import load_dotenv

load_dotenv()
DB_URL = os.getenv("DB_URL")

if not DB_URL:
    raise ValueError("FATAL ERROR: Please set the full DB_URL from Supabase in your .env file.")

try:
    engine = create_engine(DB_URL)
    db = SQLDatabase(engine)
    print("Cloud database connection successful.")
except Exception as e:
    print(f"FATAL: Could not connect to the cloud database. Error: {e}")
    engine = None
    db = None