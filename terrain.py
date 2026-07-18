"""Optical line-of-sight check between a point and a tower, using free SRTM
elevation data. This is a terrain-shadowing approximation only: it ignores
Fresnel-zone clearance, foliage attenuation, tower height/antenna direction
(not published in the source data) and signal strength. A blocked line is a
strong signal there won't be coverage; a clear line is necessary but not
sufficient for it.
"""

import requests

ELEVATION_URL = "https://api.opentopodata.org/v1/srtm30m"
REQUEST_TIMEOUT = 20
MAX_LOCATIONS_PER_CALL = 100

PROFILE_STEPS = 12  # 13 sample points per tower, including both endpoints
DEVICE_HEIGHT_M = 1.5  # handheld phone height above ground
TOWER_HEIGHT_M = 25  # rough estimate — real tower heights aren't published
CLEARANCE_MARGIN_M = 5  # small buffer so grazing terrain doesn't count as clear
EARTH_RADIUS_KM = 6371.0


def profile_locations(lat, lon, tlat, tlon, steps=PROFILE_STEPS):
    return [
        (lat + (tlat - lat) * i / steps, lon + (tlon - lon) * i / steps)
        for i in range(steps + 1)
    ]


def fetch_elevations(locations):
    """locations: list of (lat, lon) tuples. Returns elevations in meters,
    same order (None where the dataset has no data, e.g. over water)."""
    elevations = []
    for i in range(0, len(locations), MAX_LOCATIONS_PER_CALL):
        chunk = locations[i : i + MAX_LOCATIONS_PER_CALL]
        loc_str = "|".join(f"{lat},{lon}" for lat, lon in chunk)
        resp = requests.get(
            ELEVATION_URL, params={"locations": loc_str}, timeout=REQUEST_TIMEOUT
        )
        resp.raise_for_status()
        data = resp.json()
        if data.get("status") != "OK":
            raise RuntimeError(f"elevation lookup failed: {data.get('status')}")
        elevations.extend(r["elevation"] for r in data["results"])
    return elevations


def _curvature_bulge_m(d1_km: float, d2_km: float) -> float:
    """Earth-curvature drop, in meters, of a straight line measured against
    local elevation at a point d1_km from one end and d2_km from the other."""
    return (d1_km * d2_km) / (2 * EARTH_RADIUS_KM) * 1000


def line_of_sight_clear(
    elevations,
    total_distance_km: float,
    start_height_m: float = DEVICE_HEIGHT_M,
    end_height_m: float = TOWER_HEIGHT_M,
    clearance_m: float = CLEARANCE_MARGIN_M,
    steps: int = PROFILE_STEPS,
) -> bool:
    """elevations: terrain elevations sampled at even fractions from start to
    end (length steps+1, endpoints included). Returns True if the straight
    line between (start + start_height_m) and (end + end_height_m) clears
    every sampled terrain point, earth curvature included."""
    start_h = elevations[0] + start_height_m
    end_h = elevations[-1] + end_height_m
    for i, elev in enumerate(elevations):
        f = i / steps
        line_h = start_h + (end_h - start_h) * f
        d1 = total_distance_km * f
        d2 = total_distance_km * (1 - f)
        terrain_h = elev + _curvature_bulge_m(d1, d2)
        # Required clearance tapers to zero at both endpoints (the device/
        # tower stand right on the ground there) and peaks at the midpoint —
        # a flat margin would falsely flag every profile as blocked right
        # next to either endpoint.
        required_clearance = clearance_m * 4 * f * (1 - f)
        if terrain_h > line_h - required_clearance:
            return False
    return True
