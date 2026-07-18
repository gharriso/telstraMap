"""When a point is terrain-blocked from every nearby tower, search nearby
high ground for a spot that does have line of sight — useful as a "walk this
way for signal" suggestion. This only checks terrain; it says nothing about
whether there's a safe or passable route to the suggested spot.
"""

import math

from terrain import PROFILE_STEPS, fetch_elevations, line_of_sight_clear, profile_locations
from towers import haversine_km

EARTH_RADIUS_M = 6371000.0

CANDIDATE_BEARINGS_DEG = [0, 45, 90, 135, 180, 225, 270, 315]
CANDIDATE_DISTANCES_M = [200, 500, 1000]
MIN_ELEVATION_GAIN_M = 5
MAX_CANDIDATES_TO_CHECK = 4
TOWERS_PER_CANDIDATE = 6

COMPASS_DIRECTIONS = ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]


def _offset_point(lat, lon, distance_m, bearing_deg):
    """Small-distance planar offset — accurate enough within a few km."""
    bearing = math.radians(bearing_deg)
    lat_rad = math.radians(lat)
    dlat = (distance_m * math.cos(bearing)) / EARTH_RADIUS_M
    dlon = (distance_m * math.sin(bearing)) / (EARTH_RADIUS_M * math.cos(lat_rad))
    return lat + math.degrees(dlat), lon + math.degrees(dlon)


def _compass_direction(bearing_deg):
    idx = round(bearing_deg / 45) % 8
    return COMPASS_DIRECTIONS[idx]


def find_los_escape(lat, lon, point_elev, towers):
    """Search a ring of nearby candidate points (up to 1km out) for one that
    both gains meaningful elevation and has clear line of sight to one of
    `towers` (the same list already found for the original point). Returns a
    dict describing the best candidate, or None if nothing nearby clears."""
    if not towers or point_elev is None:
        return None

    candidates = []
    for distance_m in CANDIDATE_DISTANCES_M:
        for bearing in CANDIDATE_BEARINGS_DEG:
            clat, clon = _offset_point(lat, lon, distance_m, bearing)
            candidates.append({"lat": clat, "lon": clon, "distance_m": distance_m, "bearing": bearing})

    elevations = fetch_elevations([(c["lat"], c["lon"]) for c in candidates])
    for c, e in zip(candidates, elevations):
        c["elevation_gain_m"] = (e - point_elev) if e is not None else None

    ranked = [c for c in candidates if (c["elevation_gain_m"] or 0) >= MIN_ELEVATION_GAIN_M]
    # Prefer efficient climbs: most elevation gained per meter walked.
    ranked.sort(key=lambda c: c["elevation_gain_m"] / c["distance_m"], reverse=True)

    nearest_towers = towers[:TOWERS_PER_CANDIDATE]
    chunk_size = PROFILE_STEPS + 1

    for c in ranked[:MAX_CANDIDATES_TO_CHECK]:
        all_locations = []
        for t in nearest_towers:
            all_locations.extend(profile_locations(c["lat"], c["lon"], t["lat"], t["lon"]))
        try:
            profile_elevs = fetch_elevations(all_locations)
        except Exception:
            continue
        for i, t in enumerate(nearest_towers):
            chunk = profile_elevs[i * chunk_size : (i + 1) * chunk_size]
            if any(e is None for e in chunk):
                continue
            distance_km = haversine_km(c["lat"], c["lon"], t["lat"], t["lon"])
            if line_of_sight_clear(chunk, distance_km):
                return {
                    "lat": c["lat"],
                    "lon": c["lon"],
                    "distance_m": c["distance_m"],
                    "direction": _compass_direction(c["bearing"]),
                    "elevation_gain_m": c["elevation_gain_m"],
                    "tower_distance_km": distance_km,
                }
    return None
