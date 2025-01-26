import os
from dotenv import load_dotenv
from app import run_app

load_dotenv()

API_HOST = os.getenv("HOST", "127.0.0.1")
API_PORT = int(os.getenv("PORT", 8080))
API_USERNAME = os.getenv("BASIC_AUTH_USERNAME")
API_PASSWORD = os.getenv("BASIC_AUTH_PASSWORD")

if not API_USERNAME or not API_PASSWORD:
    raise RuntimeError("BASIC_AUTH_USERNAME or BASIC_AUTH_PASSWORD not set in .env file")

if __name__ == "__main__":
    run_app(host=API_HOST, port=int(API_PORT))
