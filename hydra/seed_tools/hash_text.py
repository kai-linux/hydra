"""
name: hash_text
description: Compute a cryptographic hash (md5, sha1, sha256, sha512) of a string.
"""

import hashlib


def run(text: str, algorithm: str = "sha256") -> str:
    """Return the hex digest of a string using the given algorithm.

    Args:
        text: The input string.
        algorithm: One of "md5", "sha1", "sha256", "sha512".

    Returns:
        The hex digest, or an error message for unsupported algorithms.
    """
    algo = algorithm.strip().lower()
    supported = {"md5", "sha1", "sha256", "sha512"}
    if algo not in supported:
        return f"Unsupported algorithm '{algorithm}'. Use one of: {sorted(supported)}"

    h = hashlib.new(algo)
    h.update(text.encode("utf-8"))
    return h.hexdigest()
