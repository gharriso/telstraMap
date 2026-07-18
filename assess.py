"""Combine the modeled coverage polygon with real tower locations and terrain
line-of-sight to give a more reliable verdict, especially in valleys/hills
where the polygon (modeled for an external car antenna, ignoring terrain)
tends to overstate coverage.
"""

from coverage import has_telstra_coverage
from escape import find_los_escape
from terrain import PROFILE_STEPS, fetch_elevations, line_of_sight_clear, profile_locations
from towers import nearby_telstra_towers

# Verdicts:
#   "no_coverage"  — polygon says no. Trustworthy: real coverage is even less
#                    likely than this generous model suggests.
#   "likely"       — polygon says yes AND at least one nearby tower has clear
#                    line of sight.
#   "blocked"      — polygon says yes, but terrain blocks line of sight to
#                    every nearby tower checked. Probably no real signal.
#   "modeled_only" — polygon says yes but towers/terrain couldn't be checked
#                    (no tower records nearby, or a lookup failed).


def assess_point(lat: float, lon: float) -> dict:
    result = {
        "lat": lat,
        "lon": lon,
        "polygon_covered": None,
        "towers_checked": [],
        "verdict": "unknown",
        "note": "",
        "escape": None,
    }

    result["polygon_covered"] = has_telstra_coverage(lat, lon)
    if not result["polygon_covered"]:
        result["verdict"] = "no_coverage"
        return result

    try:
        towers = nearby_telstra_towers(lat, lon)
    except Exception as e:
        result["verdict"] = "modeled_only"
        result["note"] = f"Couldn't look up nearby towers: {e}"
        return result

    if not towers:
        result["verdict"] = "modeled_only"
        result["note"] = "No Telstra tower records found nearby to check line of sight."
        return result

    all_locations = []
    for t in towers:
        all_locations.extend(profile_locations(lat, lon, t["lat"], t["lon"]))

    try:
        elevations = fetch_elevations(all_locations)
    except Exception as e:
        result["verdict"] = "modeled_only"
        result["note"] = f"Couldn't check terrain: {e}"
        return result

    chunk_size = PROFILE_STEPS + 1
    any_visible = False
    for i, t in enumerate(towers):
        chunk = elevations[i * chunk_size : (i + 1) * chunk_size]
        if any(e is None for e in chunk):
            visible = None
        else:
            visible = line_of_sight_clear(chunk, t["distance_km"])
            if visible:
                any_visible = True
        result["towers_checked"].append({**t, "visible": visible})

    result["verdict"] = "likely" if any_visible else "blocked"

    if result["verdict"] == "blocked":
        point_elev = elevations[0] if elevations else None
        try:
            result["escape"] = find_los_escape(lat, lon, point_elev, towers)
        except Exception as e:
            result["note"] = f"Nearby high-ground search failed: {e}"

    return result
