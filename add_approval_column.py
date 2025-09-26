from supabase import create_client, Client
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY")

if not SUPABASE_URL or not SUPABASE_SERVICE_KEY:
    print("Error: Missing SUPABASE_URL or SUPABASE_SERVICE_KEY in .env")
    exit(1)

supabase: Client = create_client(SUPABASE_URL, SUPABASE_SERVICE_KEY)

try:
    # Add column if not exists (using raw SQL)
    response = supabase.rpc('run_sql', {
        'query': """
        ALTER TABLE order_restaurants 
        ADD COLUMN IF NOT EXISTS approval_status TEXT DEFAULT 'pending';
        """
    }).execute()
    print("Column 'approval_status' added successfully (or already exists).")
    print(response)
except Exception as e:
    print(f"Error adding column: {e}")
