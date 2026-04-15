"""
name: wiki_summary
description: Fetch a short summary of a topic from Wikipedia.
"""

import urllib.parse

import httpx


def run(topic: str, sentences: int = 3) -> str:
    """Return a plain-text summary of a Wikipedia topic.

    Args:
        topic: The subject to look up (e.g. "Ada Lovelace").
        sentences: Approximate number of sentences from the summary to return.

    Returns:
        The extract text, or an error message.
    """
    slug = urllib.parse.quote(topic.strip().replace(" ", "_"))
    url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}"
    headers = {"User-Agent": "hydra-agent/0.1 (+https://github.com/kai-linux/hydra)"}
    try:
        resp = httpx.get(url, headers=headers, timeout=10, follow_redirects=True)
        if resp.status_code == 404:
            return f"No Wikipedia page found for '{topic}'."
        resp.raise_for_status()
        data = resp.json()
    except httpx.HTTPError as e:
        return f"Error fetching Wikipedia: {e}"
    except ValueError:
        return "Wikipedia returned invalid JSON."

    extract = data.get("extract", "")
    if not extract:
        return f"No summary available for '{topic}'."

    parts = extract.split(". ")
    return ". ".join(parts[:sentences]).strip() + ("." if not extract.endswith(".") else "")
