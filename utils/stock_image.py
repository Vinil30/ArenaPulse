"""Free internet images, used when AI image generation is unavailable."""
import random
import time
from io import BytesIO

import requests
from PIL import Image

COMMONS_API = "https://commons.wikimedia.org/w/api.php"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
RANDOM_PHOTO_URL = "https://picsum.photos/720/1280"
HEADERS = {"User-Agent": "news-image-fetcher/1.0"}
TIMEOUT = 15

TOPIC_QUERIES = {
    "geography": "mountain landscape",
    "sports": "sports stadium",
    "space": "galaxy nebula",
    "gaming": "video game controller",
    "e-sports": "esports tournament",
    "crypto": "bitcoin",
    "stocks": "stock exchange",
    "health": "hospital",
    "fitness": "gym equipment",
    "weather": "storm clouds",
    "reality-shows": "television studio",
    "start-ups": "office laptop",
    "tech": "computer circuit",
    "anime": "Akihabara",
    "movies": "cinema theater",
    "meme": "funny cat",
    "others": "newspaper",
}


def _download(url):
    response = requests.get(url, headers=HEADERS, timeout=TIMEOUT)
    response.raise_for_status()
    return Image.open(BytesIO(response.content)).convert("RGB")


def _search_commons(query):
    """Return thumbnail URLs of matching photos that need no permission or credit."""
    response = requests.get(COMMONS_API, headers=HEADERS, timeout=TIMEOUT, params={
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query} filemime:image/jpeg haslicense:unrestricted",
        "gsrnamespace": 6,
        "gsrlimit": 10,
        "prop": "imageinfo",
        "iiprop": "url|size",
        "iiurlwidth": 960,
    })
    response.raise_for_status()
    data = response.json()
    if "error" in data:  # e.g. "search is too busy", sent with status 200
        raise RuntimeError(data["error"].get("info", "Commons search error"))
    pages = data.get("query", {}).get("pages", {}).values()
    urls = []
    for page in pages:
        info = (page.get("imageinfo") or [{}])[0]
        if info.get("thumburl") and min(info.get("width", 0), info.get("height", 0)) >= 500:
            urls.append(info["thumburl"])
    return urls


def _search_openverse(query):
    """Return thumbnail URLs of matching public-domain images."""
    response = requests.get(OPENVERSE_API, headers=HEADERS, timeout=TIMEOUT, params={
        "q": query,
        "license": "cc0,pdm",
        "category": "photograph",
        "page_size": 10,
    })
    response.raise_for_status()
    return [
        image["thumbnail"] for image in response.json().get("results", [])
        if image.get("thumbnail") and min(image.get("width") or 0, image.get("height") or 0) >= 500
    ]


def fetch_stock_image(search=None, topic=None):
    """Try the article's search phrase, then its topic, then any random photo."""
    topic_query = TOPIC_QUERIES.get(str(topic or "").strip().lower(), TOPIC_QUERIES["others"])
    queries = [q for q in (str(search or "").strip(), topic_query) if q]
    for source in (_search_commons, _search_openverse):
        for i, query in enumerate(queries):
            if i:
                time.sleep(2)  # stay under the free services' rate limits
            try:
                urls = source(query)
                if urls:
                    return _download(random.choice(urls))
            except Exception as e:
                print(f"{source.__name__} for '{query}' failed: {e}")
    return _download(RANDOM_PHOTO_URL)
