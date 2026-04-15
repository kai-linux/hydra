"""
name: currency_convert
description: Convert an amount between two currencies using live exchange rates.
"""

import httpx


def run(amount: float, from_currency: str, to_currency: str) -> str:
    """Convert an amount between currencies using open.er-api.com.

    Args:
        amount: The numeric amount to convert.
        from_currency: ISO 4217 code (e.g. "USD", "EUR", "JPY").
        to_currency: ISO 4217 code (e.g. "USD", "EUR", "JPY").

    Returns:
        A human-readable conversion line, or an error message.
    """
    src = from_currency.strip().upper()
    dst = to_currency.strip().upper()
    url = f"https://open.er-api.com/v6/latest/{src}"
    try:
        resp = httpx.get(url, timeout=10)
        resp.raise_for_status()
        data = resp.json()
    except httpx.HTTPError as e:
        return f"Error fetching rates: {e}"
    except ValueError:
        return "Rate API returned invalid JSON."

    if data.get("result") != "success":
        return f"Rate lookup failed: {data.get('error-type', 'unknown error')}"

    rates = data.get("rates", {})
    rate = rates.get(dst)
    if rate is None:
        return f"Unknown currency code: {dst}"

    converted = amount * rate
    return f"{amount:.2f} {src} = {converted:.2f} {dst} (rate {rate})"
