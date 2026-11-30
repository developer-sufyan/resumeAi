from urllib.parse import urlencode, urlsplit, urlunsplit, parse_qsl


def search_url(url: str, **params: str) -> str:
    return f"{url}?{urlencode(params)}" if params else url


def canonical_url(url: str) -> str:
    parts = urlsplit(url)
    query = urlencode(sorted(
        (key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True)
        if not key.lower().startswith("utm_") and key.lower() not in {"trk", "fbclid", "gclid"}
    ))
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), query, ""))
