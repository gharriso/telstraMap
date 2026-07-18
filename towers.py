"""Look up nearby Telstra mobile tower locations from the Australian
government's spatial data portal (ACCC infrastructure asset submissions).
"""

import math

import requests

SITES_URL = (
    "https://spatial.infrastructure.gov.au/server/rest/services/"
    "Communications/Mobile_Phone_Sites/MapServer/0/query"
)

REQUEST_TIMEOUT = 15
LTE_BAND_FIELDS = ["LTE700", "LTE900", "LTE1800", "LTE2100", "LTE2600"]


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def nearby_telstra_towers(lat: float, lon: float, radius_km: float = 30, limit: int = 12):
    """Return up to `limit` nearest Telstra LTE tower sites within radius_km,
    sorted by distance, as dicts with lat/lon/distance_km."""
    params = {
        "where": "MNO='Telstr'",
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "inSR": 4326,
        "distance": radius_km,
        "units": "esriSRUnit_Kilometer",
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": ",".join(["Latitude", "Longitude"] + LTE_BAND_FIELDS),
        "returnGeometry": "false",
        "f": "json",
    }
    resp = requests.get(SITES_URL, params=params, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(data["error"].get("message", "tower query failed"))

    towers = []
    for feature in data.get("features", []):
        attrs = feature["attributes"]
        tlat, tlon = attrs.get("Latitude"), attrs.get("Longitude")
        if tlat is None or tlon is None:
            continue
        if not any(attrs.get(band) == "Y" for band in LTE_BAND_FIELDS):
            continue
        towers.append(
            {"lat": tlat, "lon": tlon, "distance_km": haversine_km(lat, lon, tlat, tlon)}
        )

    towers.sort(key=lambda t: t["distance_km"])
    return towers[:limit]
