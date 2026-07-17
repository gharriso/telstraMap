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
4. The app looks up Telstra coverage at each point using the Australian
   government's public spatial data portal, which republishes Telstra's own
   coverage submissions to the ACCC as a queryable layer (Telstra's own
   coverage map API blocks direct/non-browser queries).

Coverage data is a modeled 2022 snapshot of *any* Telstra signal — it doesn't
distinguish 3G/4G/5G or signal strength, so treat it as a rough planning aid,
not a guarantee. Carry a PLB or satellite messenger in remote areas.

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
- `coverage.py` — queries the Telstra coverage layer for a given point
