"""
name: url_unshorten
description: Resolve a shortened URL to its final destination by following redirects.
"""

import httpx


def run(url: str, max_redirects: int = 10, timeout: int = 10) -> str:
    """Follow redirects on a URL and return the final resolved URL.

    Args:
        url: The (possibly shortened) URL to resolve.
        max_redirects: Maximum number of redirects to follow.
        timeout: Request timeout in seconds.

    Returns:
        The final URL after redirects, or an error message.
    """
    try:
        with httpx.Client(follow_redirects=True, max_redirects=max_redirects, timeout=timeout) as c:
            resp = c.head(url)
            if resp.status_code >= 400:
                resp = c.get(url)
            return str(resp.url)
    except httpx.HTTPError as e:
        return f"Error resolving {url}: {e}"
