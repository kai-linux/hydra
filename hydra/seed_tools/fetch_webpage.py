"""
name: fetch_webpage
description: Fetch the text content of a web page and return up to a character limit.
"""

import httpx


def run(url: str, max_chars: int = 5000, timeout: int = 10) -> str:
    """Fetch a URL and return its text body, truncated to max_chars.

    Args:
        url: The URL to fetch.
        max_chars: Maximum number of characters to return.
        timeout: Request timeout in seconds.

    Returns:
        The page body text, or an error message.
    """
    try:
        resp = httpx.get(url, timeout=timeout, follow_redirects=True)
        resp.raise_for_status()
        text = resp.text
        if len(text) > max_chars:
            text = text[:max_chars] + f"\n... [truncated, {len(resp.text)} total chars]"
        return text
    except httpx.HTTPError as e:
        return f"Error fetching {url}: {e}"
