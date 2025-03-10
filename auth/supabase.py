from supabase import create_client, Client
from env import SUPABASE_URL, SUPABASE_KEY

def init_supabase() -> Client:
  
  if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError("Supabase credentials are missing from the environment variables")
    
  supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
  return supabase

if __name__ == "__main__":
  try:
    supabase = init_supabase()
    print("Successfully connected to Supabase!")
  except Exception as e:
    print(f"Failed to connect to Supabase: {e}")
