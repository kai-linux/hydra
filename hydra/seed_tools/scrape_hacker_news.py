"""
name: scrape_hacker_news
description: Fetch the top stories from Hacker News with title, score, and URL.
"""

import httpx

API = "https://hacker-news.firebaseio.com/v0"


def run(num_stories: int = 5) -> str:
    """Return the current top N Hacker News stories.

    Args:
        num_stories: How many top stories to return (1-30).

    Returns:
        A formatted list of stories, or an error message.
    """
    n = max(1, min(int(num_stories), 30))
    try:
        top = httpx.get(f"{API}/topstories.json", timeout=10).json()[:n]
        lines = []
        for i, sid in enumerate(top, 1):
            item = httpx.get(f"{API}/item/{sid}.json", timeout=10).json() or {}
            title = item.get("title", "(no title)")
            score = item.get("score", 0)
            url = item.get("url") or f"https://news.ycombinator.com/item?id={sid}"
            lines.append(f"{i}. [{score}] {title}\n   {url}")
        return "\n".join(lines)
    except httpx.HTTPError as e:
        return f"Error fetching Hacker News: {e}"
    except (ValueError, KeyError) as e:
        return f"Unexpected response from Hacker News: {e}"
