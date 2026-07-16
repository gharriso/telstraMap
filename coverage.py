"""Lookup Telstra mobile coverage at a point using the Australian government's
spatial data portal, which republishes Telstra's own ACCC coverage submissions
as a queryable ArcGIS layer (Telstra's own map service blocks direct queries).
"""

import requests

TELSTRA_LAYER_URL = (
    "https://spatial.infrastructure.gov.au/server/rest/services/"
    "Communications/Mobile_Phone_Coverage_by_provider/MapServer/2/query"
)

REQUEST_TIMEOUT = 15


def has_telstra_coverage(lat: float, lon: float) -> bool:
    """Return True if the point falls inside Telstra's modeled coverage area."""
    params = {
        "geometry": f"{lon},{lat}",
        "geometryType": "esriGeometryPoint",
        "inSR": 4326,
        "spatialRel": "esriSpatialRelIntersects",
        "outFields": "OBJECTID",
        "returnGeometry": "false",
        "f": "json",
    }
    resp = requests.get(TELSTRA_LAYER_URL, params=params, timeout=REQUEST_TIMEOUT)
    resp.raise_for_status()
    data = resp.json()
    if "error" in data:
        raise RuntimeError(data["error"].get("message", "coverage query failed"))
    return len(data.get("features", [])) > 0
