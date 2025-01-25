import requests
from instaloader import Instaloader, Post

def get_instagram_reel(shortcode: str, timeout = 10):

    """
    Fetch the video content for a given Instagram shortcode.
    Args:
        shortcode (str): The Instagram post shortcode.
    Returns:
        bytes: The video content if successful, otherwise None.
    """
    try:
        loader = Instaloader()
        post = Post.from_shortcode(loader.context, shortcode)
        if not post.is_video:
            return None
        video_url = post.video_url
        response = requests.get(video_url, timeout=timeout)
        if response.status_code == 200:
            return response.content
        print(
            f"Failed to fetch video content. HTTP Status: {response.status_code}"
        )
    except Exception as e:
        print(f"Error fetching video content for shortcode {shortcode}: {e}")
    return None

def get_instagram_shortcode(url: str) -> str:
    """
    Fetch the shortcode from an Instagram URL.
    Args:
      url (str): The Instagram URL or shortcode.
    Returns:
      str: The shortcode extracted from the URL or shortcode directly.
    """
    if "http" in url:
        if "instagram.com" not in url or "reel" not in url:
            return None
        parts = url.split("/")
        if len(parts) >= 2:
            return parts[-2]
        return None
    else:
        return url
