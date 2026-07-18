import folium
import streamlit as st
from streamlit_folium import st_folium

from assess import assess_point
from location import parse_coordinates

st.set_page_config(page_title="Hike Coverage Check", page_icon="🥾")

st.title("🥾 Hike Coverage Check")
st.caption(
    "Paste the trailhead location (and end point, if different) to check for "
    "Telstra mobile coverage before you set off — useful for peace of mind "
    "about car trouble at the start/end of a hike."
)

with st.expander("How do I get a location to paste in?"):
    st.markdown(
        "1. In AllTrails (or Strava, Gaia GPS, etc.), open the trail and tap "
        "**Get Directions** — this opens Google Maps or Apple Maps with a pin "
        "at the exact point.\n"
        "2. In Google Maps, tap **Share** and copy the link.\n"
        "3. Paste that link below — or just paste raw `lat, lon` text if you "
        "already have coordinates."
    )

col1, col2 = st.columns(2)
with col1:
    start_input = st.text_input("Start / trailhead location", key="start")
with col2:
    end_input = st.text_input("End location (optional, if different)", key="end")

check = st.button("Check coverage", type="primary")

if check:
    st.session_state.pop("errors", None)
    st.session_state.pop("results", None)
    if not start_input.strip():
        st.session_state.errors = ["Enter at least a start location."]
    else:
        points = [("Start", start_input)]
        if end_input.strip():
            points.append(("End", end_input))

        results = []
        errors = []
        with st.spinner("Checking modeled coverage, terrain line of sight, and nearby high ground..."):
            for label, raw in points:
                coords = parse_coordinates(raw)
                if coords is None:
                    errors.append(
                        f"Couldn't understand the {label.lower()} location. "
                        "Paste a Google Maps link or 'lat, lon' text."
                    )
                    continue
                lat, lon = coords
                try:
                    assessment = assess_point(lat, lon)
                except Exception as e:
                    errors.append(f"Coverage lookup failed for {label.lower()}: {e}")
                    continue
                results.append((label, assessment))

        st.session_state.results = results
        st.session_state.errors = errors

for error in st.session_state.get("errors", []):
    st.error(error)

VERDICT_DISPLAY = {
    "no_coverage": (
        st.error,
        "No known Telstra coverage, even under the optimistic modeled polygon.",
    ),
    "likely": (
        st.success,
        "Modeled as covered, and at least one nearby Telstra tower has a clear "
        "line of sight — good chance of signal.",
    ),
    "blocked": (
        st.error,
        "Modeled as covered, but terrain blocks line of sight to every nearby "
        "Telstra tower checked — signal is unlikely despite the modeled polygon.",
    ),
    "modeled_only": (
        st.warning,
        "Modeled as covered, but the terrain/tower check couldn't run — treat "
        "as a maybe, not a yes.",
    ),
}

results = st.session_state.get("results", [])
for label, assessment in results:
    lat, lon = assessment["lat"], assessment["lon"]
    verdict = assessment["verdict"]
    display_fn, message = VERDICT_DISPLAY[verdict]
    display_fn(f"{label} ({lat:.5f}, {lon:.5f}): {message}")
    if assessment["note"]:
        st.caption(assessment["note"])

    escape = assessment.get("escape")
    if verdict == "blocked":
        if escape:
            st.info(
                f"{label}: try climbing ~{escape['distance_m']}m {escape['direction']} "
                f"(~{escape['elevation_gain_m']:.0f}m higher, {escape['lat']:.5f}, "
                f"{escape['lon']:.5f}) — that spot has clear line of sight to a Telstra "
                f"tower {escape['tower_distance_km']:.1f}km away. This only checks "
                "terrain, not whether there's a safe route there."
            )
        else:
            st.caption(
                f"{label}: searched up to 1km of nearby high ground without finding "
                "clear line of sight to a tower — you may need to go further, or in "
                "a different direction than checked."
            )

if results:
    center = results[0][1]["lat"], results[0][1]["lon"]
    m = folium.Map(location=center, zoom_start=11)
    marker_color = {"no_coverage": "red", "blocked": "red", "likely": "green", "modeled_only": "orange"}
    for label, assessment in results:
        lat, lon = assessment["lat"], assessment["lon"]
        folium.Marker(
            location=(lat, lon),
            tooltip=f"{label}: {assessment['verdict']}",
            icon=folium.Icon(color=marker_color[assessment["verdict"]]),
        ).add_to(m)
        escape = assessment.get("escape")
        if escape:
            folium.Marker(
                location=(escape["lat"], escape["lon"]),
                tooltip=f"{label}: suggested high ground, {escape['distance_m']}m "
                f"{escape['direction']}, +{escape['elevation_gain_m']:.0f}m",
                icon=folium.Icon(color="blue", icon="arrow-up"),
            ).add_to(m)
            folium.PolyLine(
                locations=[(lat, lon), (escape["lat"], escape["lon"])],
                color="blue",
                dash_array="5",
            ).add_to(m)
        for t in assessment["towers_checked"]:
            if t["visible"] is True:
                tower_color = "green"
            elif t["visible"] is False:
                tower_color = "gray"
            else:
                tower_color = "lightgray"
            folium.CircleMarker(
                location=(t["lat"], t["lon"]),
                radius=5,
                color=tower_color,
                fill=True,
                fill_opacity=0.8,
                tooltip=f"Telstra tower, {t['distance_km']:.1f}km away — "
                f"{'clear line of sight' if t['visible'] else 'blocked' if t['visible'] is False else 'unknown'}",
            ).add_to(m)
    st_folium(m, width=700, height=450)
    st.caption("Green dots = towers with clear line of sight. Gray dots = towers checked but blocked by terrain.")

st.divider()
st.caption(
    "Coverage data: Australian Government spatial data portal, sourced from "
    "Telstra's ACCC infrastructure submissions (2022 snapshot) and tower "
    "site locations, combined with SRTM terrain elevation for a line-of-sight "
    "check to nearby towers. The line-of-sight check is an approximation: it "
    "assumes a 25m tower height (not published in the source data), ignores "
    "Fresnel-zone clearance, foliage, antenna direction and signal strength. "
    "A clear line of sight doesn't guarantee signal, but a blocked one is a "
    "strong sign there won't be any. Treat this as a planning aid only, not a "
    "substitute for a PLB/satellite messenger in remote areas."
)
