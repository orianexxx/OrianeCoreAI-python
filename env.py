import os
from dotenv import load_dotenv

load_dotenv()

DEBUG = os.getenv("DEBUG", "True").lower() == "true"
API_TITLE = os.getenv("API_TITLE", "Oriane AI Server")
API_VERSION = os.getenv("API_VERSION", "v.0.1")
API_MESSAGE = os.getenv("API_MESSAGE", f"{API_TITLE}. Go to /docs or https://oriane.xyz")
API_LOGS = os.getenv("API_LOGS", "True").lower() == "true"
API_HOST = os.getenv("HOST", "127.0.0.1")
API_PORT = int(os.getenv("PORT", 8080))
API_USERNAME = os.getenv("API_USERNAME")
API_PASSWORD = os.getenv("API_PASSWORD")
SUPABASE_URL= os.getenv('SUPABASE_URL')
SUPABASE_KEY= os.getenv('SUPABASE_KEY')
SUPABASE_JWT_SECRET= os.getenv('SUPABASE_JWT_SECRET')
