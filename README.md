# 🔭 ocacal

**OCA Calculator**

`ocacal` (OCA Calculator) is a Python library and CLI tool developed at the **OCA Observatory**. It follows the observatory's standard tool prefix (`oca*`) and provides essential astronomical calculations.

It wraps the power of `astropy` and `astroplan` into a simple, object-oriented API to calculate:
1.  **Events:** Precise times when celestial bodies cross specific altitudes (e.g., twilight, visibility thresholds).
2.  **Ephemerides:** Positions (Alt/Az, RA/Dec) at specific times.

Works for the **Sun**, **Moon** (including phase), single **Stars**, and lists of **Stars**.

---

## 📦 Installation

Assuming the package is published on PyPI (or installed locally):

### As a Library or Dev Dependency
```bash
pip install ocacal
# or using uv
uv add ocacal

```

### As a Standalone CLI Tool

If you just want the command-line interface:

```bash
# using uv (recommended)
uv tool install ocacal

# using pipx
pipx install ocacal

```

---

## 💻 CLI Usage

The CLI outputs beautiful, formatted tables with human-readable time deltas (e.g., "in 2 hours", "5 minutes ago").

### Global Arguments

* `--lat`, `--lon`: Observer's coordinates (default: OCM Observatory).
* `--site`: Predefined `astropy` site name (e.g., `cerro_paranal`).
* `--height`: Observer's elevation in meters.

### 1. Sun & Moon

Find when the Sun crosses the horizon (0°), Civil Twilight (-6°), and Nautical Twilight (-12°):

```bash
ocacal sun events 0 -6 -12

```

Check the Moon's position and phase for specific ISO timestamps:

```bash
ocacal moon pos "2024-05-20 22:00:00" "2024-05-20 23:00:00"

```

### 2. Stars

Find when **Vega** crosses 30° altitude:

```bash
ocacal star --name Vega --ra 279.23 --dec 38.78 events 30

```

### 3. Batch Processing (File)

Process a list of stars from a file.

**File Format (`targets.txt`):**
Supports simple space/tab-separated values. Lines starting with `#` are ignored.

```text
# ID            RA      DEC
Sirius          101.28  -16.71
Betelgeuse      88.79   7.41
# Center of Milky Way
SgrA* 266.41  -29.00

```

**Command:**

```bash
ocacal stars --file targets.txt events 20 45 80

```

---

## 🐍 Library Usage

`ocacal` exposes a clean, object-oriented API for use in your own Python projects.

### Initialization

```python
from astropy.coordinates import EarthLocation
from astropy.time import Time
import astropy.units as u
from ocacal import Sun, Moon, Stars

# Define Observer Location
loc = EarthLocation(lat=-24.6*u.deg, lon=-70.2*u.deg, height=2400*u.m)
# Or use a named site
# loc = EarthLocation.of_site('paranal')

```

### Calculating Events (Altitude Crossings)

Find precise times when the Sun reaches specific altitudes.

```python
sun = Sun(loc)

# Check for horizon (0), -6, and -12 degrees
# Returns a list of event dictionaries sorted by time
events = sun.get_events_by_altitude([0, -6, -12], start_time=Time.now())

for e in events:
    print(f"Altitude {e['target_alt']}° at {e['time_utc']} (Az: {e['az']:.1f}°)")

```

### Batch Star Processing

Efficiently calculate data for multiple stars using vectorization.

```python
# Define your catalog
catalog = [
    {'id': 'Vega', 'ra': 279.23, 'dec': 38.78},
    {'id': 'Deneb', 'ra': 310.35, 'dec': 45.28}
]

stars = Stars(loc, catalog)

# Get positions for the next 5 hours in 1-hour steps
times = Time.now() + [0, 1, 2, 3, 4, 5] * u.hour
ephemeris = stars.get_ephemeris(times)

# Result is a dictionary keyed by Star ID
for star_id, data in ephemeris.items():
    print(f"--- {star_id} ---")
    for point in data:
        print(f"Time: {point['time_utc']} | Alt: {point['alt']:.2f}°")

```

---

## 🛠 Dependencies

* `astropy`: Core celestial calculations.
* `astroplan`: Observational planning utilities.
* `scipy`: Interpolation for precise event timing.
* `numpy`: Array handling.
* `rich`: Beautiful terminal output.
* `humanize`: Human-readable time deltas.

---

## 📄 License

**LGPL** (GNU Lesser General Public License)

Copyright © OCA Observatory.
