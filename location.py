"""Extract a (lat, lon) pair from either raw coordinate text or a Google Maps
link, such as the one produced by AllTrails' "Get Directions" button.
"""

import re
from urllib.parse import parse_qs, unquote, urlparse

import requests

REQUEST_TIMEOUT = 15

RAW_COORD_RE = re.compile(
    r"^\s*(-?\d{1,3}(?:\.\d+)?)\s*,\s*(-?\d{1,3}(?:\.\d+)?)\s*$"
)

MAPS_DOMAINS = ("google.com/maps", "maps.app.goo.gl", "goo.gl/maps")

# Ordered by how reliable/precise the match is: the pin location (!3d/!4d)
# beats the current map viewport center (@lat,lon,zoom), which beats
# generic query params.
URL_PATTERNS = [
    re.compile(r"!3d(-?\d+\.\d+)!4d(-?\d+\.\d+)"),
    re.compile(r"@(-?\d+\.\d+),(-?\d+\.\d+)"),
]

SHORT_LINK_HOSTS = {"maps.app.goo.gl", "goo.gl"}


def _valid(lat: float, lon: float) -> bool:
    return -90 <= lat <= 90 and -180 <= lon <= 180


def _from_query_params(url: str):
    params = parse_qs(urlparse(url).query)
    for key in ("destination", "q", "ll", "query"):
        if key in params:
            m = RAW_COORD_RE.match(params[key][0])
            if m:
                lat, lon = float(m.group(1)), float(m.group(2))
                if _valid(lat, lon):
                    return lat, lon
    return None


def _resolve_short_link(url: str) -> str:
    resp = requests.get(url, timeout=REQUEST_TIMEOUT, allow_redirects=True)
    return resp.url


def _from_path_segments(url: str):
    """Google's /maps/dir/<origin>/<destination> puts bare 'lat,lon' segments
    directly in the path (e.g. .../dir/Current+Location/-37.47,144.29). Take
    the last matching segment, since that's the destination."""
    segments = urlparse(url).path.split("/")
    match = None
    for segment in segments:
        m = RAW_COORD_RE.match(unquote(segment))
        if m:
            match = m
    if match:
        lat, lon = float(match.group(1)), float(match.group(2))
        if _valid(lat, lon):
            return lat, lon
    return None


def _looks_like_maps_url(text: str) -> bool:
    lowered = text.lower()
    return any(domain in lowered for domain in MAPS_DOMAINS)


def parse_coordinates(text: str):
    """Return (lat, lon) parsed from raw text or a Google Maps URL, or None."""
    text = text.strip()
    if not text:
        return None

    m = RAW_COORD_RE.match(text)
    if m:
        lat, lon = float(m.group(1)), float(m.group(2))
        return (lat, lon) if _valid(lat, lon) else None

    if not _looks_like_maps_url(text):
        return None

    url = text if re.match(r"^https?://", text, re.I) else f"https://{text}"
    host = urlparse(url).hostname or ""
    if host in SHORT_LINK_HOSTS:
        url = _resolve_short_link(url)

    # For /dir/ (directions) URLs, the destination path segment is the
    # literal point the user selected — it beats the '@lat,lon,zoom'
    # viewport, which is just a computed center/zoom to fit the whole route
    # on screen and can land far from either endpoint.
    if "/dir/" in urlparse(url).path:
        result = _from_path_segments(url)
        if result:
            return result

    for pattern in URL_PATTERNS:
        m = pattern.search(url)
        if m:
            lat, lon = float(m.group(1)), float(m.group(2))
            if _valid(lat, lon):
                return lat, lon

    result = _from_path_segments(url)
    if result:
        return result

    result = _from_query_params(url)
    if result:
        return result

    return None
