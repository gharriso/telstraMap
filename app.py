import folium
import streamlit as st
from streamlit_folium import st_folium

from coverage import has_telstra_coverage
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
                covered = has_telstra_coverage(lat, lon)
            except Exception as e:
                errors.append(f"Coverage lookup failed for {label.lower()}: {e}")
                continue
            results.append((label, lat, lon, covered))

        st.session_state.results = results
        st.session_state.errors = errors

for error in st.session_state.get("errors", []):
    st.error(error)

results = st.session_state.get("results", [])
for label, lat, lon, covered in results:
    if covered:
        st.warning(
            f"{label}: modeled as within Telstra's coverage area "
            f"({lat:.5f}, {lon:.5f}) — but this model is based on an external "
            "car antenna, not a handheld phone, and doesn't account for local "
            "terrain. In valleys, hills or forest, treat this as 'maybe', not "
            "'yes'."
        )
    else:
        st.error(f"{label}: No known Telstra coverage, even under the optimistic model ({lat:.5f}, {lon:.5f})")

if results:
    center = results[0][1], results[0][2]
    m = folium.Map(location=center, zoom_start=12)
    for label, lat, lon, covered in results:
        folium.Marker(
            location=(lat, lon),
            tooltip=f"{label}: {'Covered' if covered else 'No coverage'}",
            icon=folium.Icon(color="green" if covered else "red"),
        ).add_to(m)
    st_folium(m, width=700, height=450)

st.divider()
st.caption(
    "Coverage data: Australian Government spatial data portal, sourced from "
    "Telstra's ACCC infrastructure submissions (2022 snapshot). By Telstra's "
    "own documentation, these polygons model predicted coverage for an "
    "**external antenna** (e.g. a car kit), not a handheld phone, and don't "
    "account for local terrain shadowing (valleys, hills, dense forest). This "
    "means 'covered' results skew optimistic and can be wrong on the ground — "
    "a 'no coverage' result is far more trustworthy than a 'covered' one. "
    "Treat this as a planning aid only, not a substitute for a PLB/satellite "
    "messenger in remote areas."
)
