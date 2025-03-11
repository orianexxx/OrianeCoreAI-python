import os
import time
import json
import requests
from instaloader import Instaloader, Post

EMAIL = "beenzer.app@gmail.com"
USERNAME = "beenzer_app"
PASSWORD = "BeenzerApp23!"
COOKIES_FILE = "instagram_cookies.json"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.5735.110 Safari/537.36",
    "Accept": "*/*",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}

session = requests.Session()


def save_cookies():
    """ Save Instagram session cookies to a file. """
    with open(COOKIES_FILE, "w") as f:
        json.dump(session.cookies.get_dict(), f)


def load_cookies():
    """ Load Instagram session cookies from a file. """
    if os.path.exists(COOKIES_FILE):
        with open(COOKIES_FILE, "r") as f:
            cookies = json.load(f)
        session.cookies.update(cookies)
        print("✅ Loaded Instagram cookies.")
    else:
        print("⚠️ No cookies file found. Attempting login...")


def login_instagram():
    """ Login to Instagram using `requests` (email allowed). """
    login_url = "https://www.instagram.com/accounts/login/ajax/"
    timestamp = int(time.time())

    payload = {
        "enc_password": f"#PWD_INSTAGRAM_BROWSER:0:{timestamp}:{PASSWORD}",
        "username": EMAIL,  # Use email instead of username
        "queryParams": "{}",
        "optIntoOneTap": "false"
    }

    session.headers.update(HEADERS)
    session.headers.update({"X-CSRFToken": "missing"})

    # Step 1: Get CSRF token
    session.get("https://www.instagram.com/")
    csrf_token = session.cookies.get_dict().get("csrftoken", "")

    # Step 2: Login request
    session.headers.update({"X-CSRFToken": csrf_token})
    response = session.post(login_url, data=payload, headers=session.headers)

    if response.status_code == 200 and response.json().get("authenticated"):
        print("✅ Login successful!")
        save_cookies()
        return True
    else:
        print(f"❌ Login failed: {response.json()}")
        return False


def get_instagram_reel(shortcode: str, timeout=10):
    """ Fetch Instagram reel video URL using session cookies. """
    load_cookies()

    try:
        print(f"🔍 Fetching Instagram post: {shortcode}...")
        response = session.get(f"https://www.instagram.com/p/{shortcode}/", headers=HEADERS)

        if response.status_code == 403:
            print("🔒 Access Denied. Session is invalid. Try reloading cookies.")
            return None
        elif response.status_code == 200:
            print("✅ Successfully accessed Instagram. Extracting video URL...")

        post = Post.from_shortcode(Instaloader().context, shortcode)
        if not post.is_video:
            print(f"⚠️ [{shortcode}] This post is not a video.")
            return None

        video_url = post.video_url
        print(f"🎥 Found video URL: {video_url}")

        video_response = session.get(video_url, headers=HEADERS, timeout=timeout)
        if video_response.status_code == 200:
            print(f"✅ Successfully fetched video for shortcode: {shortcode}")
            return video_response.content
        else:
            print(f"❌ Failed to fetch video. HTTP {video_response.status_code}")
    except Exception as e:
        print(f"❌ Error fetching video: {e}")

    return None

def get_instagram_shortcode(url: str) -> str:
    """
    Extract the shortcode from an Instagram URL.
    """
    try:
        if "http" in url and "instagram.com" in url and "reel" in url:
            return url.rstrip("/").split("/")[-1]
        return url
    except Exception as e:
        print(f"❌ Error extracting shortcode: {e}")
    return None
