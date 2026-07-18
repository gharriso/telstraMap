# Hike Coverage Check

A small Streamlit app that checks whether there's Telstra mobile coverage at
the start and/or end of a hike — handy for peace of mind about car trouble
at the trailhead.

## How it works

1. Find your hike (e.g. on AllTrails) and tap **Get Directions** — this opens
   Google Maps (or Apple Maps) with a pin at the trailhead.
2. In Google Maps, tap **Share** and copy the link.
3. Paste that link (or raw `lat, lon` text) into the app for the start point,
   and optionally a different one for the end point.
4. The app checks each point in two stages:
   - Telstra's modeled coverage polygon, from the Australian government's
     public spatial data portal (which republishes Telstra's own ACCC
     submissions — Telstra's own coverage map API blocks direct/non-browser
     queries). This model is based on an **external car antenna**, not a
     handheld phone, and ignores terrain — so it tends to overstate coverage
     in valleys, gorges and hills.
   - If the polygon says "covered", the app then finds nearby Telstra towers
     and checks terrain **line of sight** to each one using SRTM elevation
     data, to catch cases where a hill or valley wall actually blocks the
     signal despite the modeled polygon.

A verdict of "no coverage" is reliable (the polygon is generous, so a miss
there is a strong negative). A verdict of "likely" means the polygon says yes
*and* a nearby tower has clear line of sight. A verdict of "blocked" means the
polygon says yes but every nearby tower is terrain-shadowed — treat that as a
probable no.

When a point comes back "blocked", the app also searches a ring of nearby
high ground (up to 1km out, in 8 directions) for a spot that does clear line
of sight to a tower, and suggests it (e.g. "climb ~500m N, ~90m higher") with
a marker on the map. This only checks terrain — it doesn't know whether
there's a safe or passable route to the suggested spot.

The line-of-sight check is still an approximation (assumed 25m tower height,
no Fresnel-zone clearance, no foliage/antenna data), so treat all of this as
a planning aid, not a guarantee — carry a PLB or satellite messenger in
remote areas.

## Setup

```
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run

```
source .venv/bin/activate
streamlit run app.py
```

Opens at `http://localhost:8501`.

## Files

- `app.py` — Streamlit UI
- `location.py` — extracts `(lat, lon)` from a Google Maps link or raw text
- `coverage.py` — queries the modeled Telstra coverage polygon for a point
- `towers.py` — looks up nearby Telstra tower sites
- `terrain.py` — SRTM elevation profile + line-of-sight check between a point and a tower
- `escape.py` — when blocked, searches nearby high ground for a spot with line of sight
- `assess.py` — combines the above into a single verdict per point
