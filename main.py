from env import API_HOST, API_PORT, API_USERNAME, API_PASSWORD
from app import run_app

if not API_USERNAME or not API_PASSWORD:
    raise RuntimeError("API_USERNAME or API_PASSWORD not set in .env file")

if __name__ == "__main__":
    run_app(host=API_HOST, port=int(API_PORT))
