# 🔭 ocacal

**OCA Calculator**

`ocacal` (OCA Calculator) is a Python CLI tool developed at the **OCA Observatory**. 


It wraps the power of `pyaraucaria.ephemeris` into a simple CLI to calculate:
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
## Example Output

```bash
% ocacal sun events 0 -1 5 -18 -10
Observer: Lat -24.5987, Lon -70.2013, Elev 0.0 m
                                                          Sun Events (Next 24h)                                                           
╭──────┬────────────────┬──────────────────────────────────────────────────────────────┬────────────────┬─────────────┬────────┬─────────╮
│ Body │ Target Alt (°) │ UTC Time                                                     │ Actual Alt (°) │ Azimuth (°) │ RA (°) │ Dec (°) │
├──────┼────────────────┼──────────────────────────────────────────────────────────────┼────────────────┼─────────────┼────────┼─────────┤
│ Sun  │          -18.0 │ 2025-12-28 08:24:18 (in 5 hours and 28 seconds)              │         -18.00 │      127.26 │ 277.06 │  -23.28 │
│ Sun  │          -10.0 │ 2025-12-28 09:06:55 (in 5 hours, 43 minutes and 6 seconds)   │         -10.00 │      121.45 │ 277.10 │  -23.27 │
│ Sun  │           -1.0 │ 2025-12-28 09:52:08 (in 6 hours, 28 minutes and 18 seconds)  │          -1.00 │      116.25 │ 277.13 │  -23.27 │
│ Sun  │            0.0 │ 2025-12-28 09:57:02 (in 6 hours, 33 minutes and 12 seconds)  │           0.00 │      115.74 │ 277.14 │  -23.27 │
│ Sun  │            5.0 │ 2025-12-28 10:21:13 (in 6 hours, 57 minutes and 23 seconds)  │           5.00 │      113.32 │ 277.16 │  -23.27 │
│ Sun  │            5.0 │ 2025-12-28 23:03:49 (in 19 hours, 39 minutes and 59 seconds) │           5.00 │      246.71 │ 277.74 │  -23.24 │
│ Sun  │            0.0 │ 2025-12-28 23:27:59 (in 20 hours, 4 minutes and 10 seconds)  │           0.00 │      244.30 │ 277.76 │  -23.24 │
│ Sun  │           -1.0 │ 2025-12-28 23:32:53 (in 20 hours, 9 minutes and 3 seconds)   │          -1.00 │      243.78 │ 277.76 │  -23.24 │
│ Sun  │          -10.0 │ 2025-12-29 00:18:04 (in 20 hours, 54 minutes and 14 seconds) │         -10.00 │      238.60 │ 277.79 │  -23.24 │
│ Sun  │          -18.0 │ 2025-12-29 01:00:39 (in 21 hours, 36 minutes and 50 seconds) │         -18.00 │      232.79 │ 277.83 │  -23.24 │
╰──────┴────────────────┴──────────────────────────────────────────────────────────────┴────────────────┴─────────────┴────────┴─────────╯

% ocacal moon events 0 -1 5 -18 -10
Observer: Lat -24.59866, Lon -70.20128
                                                              Moon Events (Next 24h)                                                               
╭──────┬────────────────┬──────────────────────────────────────────────────────────────┬────────────────┬─────────────┬────────┬─────────┬────────╮
│ Body │ Target Alt (°) │ UTC Time                                                     │ Actual Alt (°) │ Azimuth (°) │ RA (°) │ Dec (°) │  Phase │
├──────┼────────────────┼──────────────────────────────────────────────────────────────┼────────────────┼─────────────┼────────┼─────────┼────────┤
│ Moon │          -18.0 │ 2025-12-27 05:23:00 (in 32 minutes and 13 seconds)           │         -18.00 │      262.83 │ 356.88 │    1.04 │ 43.87% │
│ Moon │          -18.0 │ 2025-12-27 15:18:23 (in 10 hours, 27 minutes and 36 seconds) │         -18.00 │       94.11 │   3.48 │    3.68 │ 48.36% │
│ Moon │          -10.0 │ 2025-12-27 15:55:11 (in 11 hours, 4 minutes and 24 seconds)  │         -10.00 │       90.17 │   3.82 │    3.85 │ 48.64% │
│ Moon │           -1.0 │ 2025-12-27 16:36:28 (in 11 hours, 45 minutes and 41 seconds) │          -1.00 │       85.85 │   4.18 │    4.05 │ 48.96% │
│ Moon │            0.0 │ 2025-12-27 16:41:04 (in 11 hours, 50 minutes and 17 seconds) │          -0.00 │       85.37 │   4.22 │    4.07 │ 48.99% │
│ Moon │            5.0 │ 2025-12-27 17:04:04 (in 12 hours, 13 minutes and 17 seconds) │           5.00 │       82.92 │   4.41 │    4.18 │ 49.17% │
│ Moon │            5.0 │ 2025-12-28 04:12:02 (in 23 hours, 21 minutes and 15 seconds) │           5.00 │      280.39 │   8.30 │    7.16 │ 54.29% │
│ Moon │            0.0 │ 2025-12-28 04:34:50 (in 23 hours, 44 minutes and 3 seconds)  │          -0.00 │      278.13 │   8.48 │    7.25 │ 54.46% │
│ Moon │           -1.0 │ 2025-12-28 04:39:23 (in 23 hours, 48 minutes and 36 seconds) │          -1.00 │      277.69 │   8.52 │    7.26 │ 54.50% │
╰──────┴────────────────┴──────────────────────────────────────────────────────────────┴────────────────┴─────────────┴────────┴─────────┴────────╯

% ocacal star 23:39:05.0 -48:23:10.0 events 0 1 5 10
Observer: Lat -24.5987, Lon -70.2013, Elev 0.0 m
                                                         Star Events (Next 24h)                                                          
╭──────┬────────────────┬─────────────────────────────────────────────────────────────┬────────────────┬─────────────┬────────┬─────────╮
│ Body │ Target Alt (°) │ UTC Time                                                    │ Actual Alt (°) │ Azimuth (°) │ RA (°) │ Dec (°) │
├──────┼────────────────┼─────────────────────────────────────────────────────────────┼────────────────┼─────────────┼────────┼─────────┤
│ Star │            1.0 │ 2025-12-28 05:49:14 (in 8 minutes and 3 seconds)            │           1.00 │      215.65 │ 354.77 │  -48.39 │
│ Star │            0.0 │ 2025-12-28 05:56:50 (in 15 minutes and 39 seconds)          │           0.00 │      214.87 │ 354.77 │  -48.39 │
│ Star │            0.0 │ 2025-12-28 13:48:43 (in 8 hours, 7 minutes and 32 seconds)  │           0.00 │      145.13 │ 354.77 │  -48.39 │
│ Star │            1.0 │ 2025-12-28 13:56:19 (in 8 hours, 15 minutes and 8 seconds)  │           1.00 │      144.35 │ 354.77 │  -48.39 │
│ Star │            5.0 │ 2025-12-28 14:25:26 (in 8 hours, 44 minutes and 15 seconds) │           5.00 │      141.59 │ 354.77 │  -48.39 │
│ Star │           10.0 │ 2025-12-28 14:59:40 (in 9 hours, 18 minutes and 29 seconds) │          10.00 │      138.80 │ 354.77 │  -48.39 │
│ Star │           10.0 │ 2025-12-29 04:41:57 (in 23 hours and 46 seconds)            │          10.00 │      221.20 │ 354.77 │  -48.39 │
│ Star │            5.0 │ 2025-12-29 05:16:11 (in 23 hours and 35 minutes)            │           5.00 │      218.41 │ 354.77 │  -48.39 │
╰──────┴────────────────┴─────────────────────────────────────────────────────────────┴────────────────┴─────────────┴────────┴─────────╯
% ocacal --site LCO star 23:39:05.0 -48:23:10.0 pos 0:00:00 1:00 2:00 3:00 4:00 2026-12-01T11:00
Observer Site: LCO Lat -29.0033, Lon -70.7017, Elev 2282.0 m
                                Star Positions                                
╭──────┬─────────────────────┬──────────────┬─────────────┬────────┬─────────╮
│ Body │ UTC Time            │ Altitude (°) │ Azimuth (°) │ RA (°) │ Dec (°) │
├──────┼─────────────────────┼──────────────┼─────────────┼────────┼─────────┤
│ Star │ 2025-12-28 00:00:00 │        59.48 │      222.33 │ 354.77 │  -48.39 │
│ Star │ 2025-12-28 01:00:00 │        50.06 │      228.20 │ 354.77 │  -48.39 │
│ Star │ 2025-12-28 02:00:00 │        40.11 │      229.59 │ 354.77 │  -48.39 │
│ Star │ 2025-12-28 03:00:00 │        30.16 │      228.36 │ 354.77 │  -48.39 │
│ Star │ 2025-12-28 04:00:00 │        20.54 │      225.32 │ 354.77 │  -48.39 │
│ Star │ 2026-12-01 11:00:00 │       -12.18 │      187.14 │ 354.77 │  -48.39 │
╰──────┴─────────────────────┴──────────────┴─────────────┴────────┴─────────╯
```
---

## 🐍 Library Usage

`ocacal` Bases on 
[`pyaraucaria.ephemeris`](https://github.com/araucaria-project/pyaraucaria/blob/master/pyaraucaria/ephemeris.py) 
classes `Sun`, `Moon`, `Star` and `Stars`.

---

## 🛠 Dependencies

* `pyaraucaria`: Core astronomical utilities.
* `astropy`: Core celestial calculations.
* `rich`: Beautiful terminal output.
* `humanize`: Human-readable time deltas.

---

## 📄 License

**LGPL** (GNU Lesser General Public License)

Copyright © OCA Observatory.
