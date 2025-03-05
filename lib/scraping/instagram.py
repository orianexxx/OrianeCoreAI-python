import requests
from instaloader import Instaloader, Post

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36"
}

def get_instagram_reel(shortcode: str, timeout=10, retries=3):
    """
    Fetch the video content for a given Instagram shortcode.
    Args:
        shortcode (str): The Instagram post shortcode.
    Returns:
        bytes: The video content if successful, otherwise None.
    """
    loader = Instaloader()
    
    try:
        post = Post.from_shortcode(loader.context, shortcode)

        if not post.is_video:
            print("This post is not a video.")
            return None
        
        video_url = post.video_url

        session = requests.Session()
        session.headers.update(HEADERS)

        for attempt in range(retries):
            try:
                response = session.get(video_url, timeout=timeout)
                if response.status_code == 200:
                    return response.content
                else:
                    print(f"Attempt {attempt + 1}: Failed to fetch video. Status: {response.status_code}")
            except requests.exceptions.RequestException as e:
                print(f"Attempt {attempt + 1}: Network error: {e}")

    except Exception as e:
        print(f"Error fetching video content for shortcode {shortcode}: {e}")

    return None


def get_instagram_shortcode(url: str) -> str:
    """
    Extract the shortcode from an Instagram URL.
    Args:
      url (str): The Instagram URL or shortcode.
    Returns:
      str: The extracted shortcode or None.
    """
    try:
        if "http" in url:
            if "instagram.com" not in url or "reel" not in url:
                print("Invalid Instagram URL")
                return None
            parts = url.rstrip("/").split("/")
            if len(parts) >= 2:
                return parts[-1]
        else:
            return url
    except Exception as e:
        print(f"Error extracting shortcode: {e}")
    return None
