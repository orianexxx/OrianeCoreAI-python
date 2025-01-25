import os
from dotenv import load_dotenv
from app import run_app

load_dotenv()

PORT = os.environ.get('PORT', 8080)
USERNAME = os.getenv("BASIC_AUTH_USERNAME")
PASSWORD = os.getenv("BASIC_AUTH_PASSWORD")

if not USERNAME or not PASSWORD:
    raise RuntimeError("BASIC_AUTH_USERNAME or BASIC_AUTH_PASSWORD not set in .env file")

if __name__ == "__main__":
    run_app(host="127.0.0.1", port=int(PORT))
