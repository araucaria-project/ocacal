# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "astropy",
#     "astroplan",
#     "numpy",
#     "scipy",
#     "rich",
#     "humanize",
#     "pyaraucaria"
# ]
# ///

import argparse
import sys
import csv
from datetime import datetime, timezone
from typing import List, Dict, Union, Optional

import numpy as np
from scipy.interpolate import UnivariateSpline
from rich.console import Console
from rich.table import Table
from rich import box
import humanize

import astropy.units as u
from astropy.time import Time
from astropy.coordinates import SkyCoord, EarthLocation, AltAz, get_body
from astropy.coordinates.errors import UnknownSiteException
from astroplan import moon_illumination

from pyaraucaria.coordinates import ra_to_decimal, dec_to_decimal

# Initialize Rich console for elegant output
console = Console()


# ==========================================
# Core Library Classes
# ==========================================

class CelestialBody:
    """
    Base class for celestial calculations handling location and time grids.
    """

    def __init__(self, location: EarthLocation):
        """
        Initialize with an observer's location.

        :param location: astropy.coordinates.EarthLocation object
        """
        self.location = location

    def _get_time_grid(self, start_time: Time, duration_hours: int = 24, step_minutes: int = 5) -> Time:
        """
        Generates a dense time grid for finding altitude crossings using interpolation.
        """
        times = start_time + np.arange(0, duration_hours * 60, step_minutes) * u.min
        return times

    def _find_altitude_crossings(self, target_alt_deg: float, time_grid: Time, alt_grid: u.Quantity) -> Time:
        """
        Numerically finds exact times when the object crosses the target altitude
        using cubic spline interpolation.

        :param target_alt_deg: Target altitude in degrees
        :param time_grid: Grid of astropy Times
        :param alt_grid: Grid of altitudes corresponding to time_grid
        :return: astropy.time.Time object containing crossing moments
        """
        # Shift function so that target altitude becomes zero (root finding)
        alt_values = alt_grid.deg - target_alt_deg
        time_mjd = time_grid.mjd

        # Create spline (s=0 forces the spline to pass through all points)
        spline = UnivariateSpline(time_mjd, alt_values, s=0)

        # Find roots
        roots_mjd = spline.roots()

        # Filter roots to ensure they are within the checked time range
        valid_roots = roots_mjd[(roots_mjd >= time_mjd[0]) & (roots_mjd <= time_mjd[-1])]

        return Time(valid_roots, format='mjd')

    def get_events_by_altitude(self, altitudes_deg: List[float], start_time: Optional[Time] = None):
        """Abstract method to be implemented by children."""
        raise NotImplementedError

    def get_ephemeris(self, times: Union[List[Time], Time]):
        """Abstract method to be implemented by children."""
        raise NotImplementedError


class Sun(CelestialBody):
    """
    Class for Solar calculations.
    """

    def get_events_by_altitude(self, altitudes_deg: List[float], start_time: Optional[Time] = None) -> List[Dict]:
        if start_time is None:
            start_time = Time.now()

        # Generate coarse grid for the next 24 hours
        times_grid = self._get_time_grid(start_time)
        frame = AltAz(obstime=times_grid, location=self.location)

        # Changed get_sun to get_body('sun', ...) for consistency/compatibility
        sun_coo = get_body("sun", times_grid, location=self.location).transform_to(frame)

        results = []

        for alt_target in altitudes_deg:
            # Find precise times
            event_times = self._find_altitude_crossings(alt_target, times_grid, sun_coo.alt)

            if len(event_times) > 0:
                # Calculate precise coordinates at the found times
                frame_exact = AltAz(obstime=event_times, location=self.location)
                exact_coo_altaz = get_body("sun", event_times, location=self.location).transform_to(frame_exact)
                exact_coo_icrs = get_body("sun", event_times, location=self.location)

                for i, t in enumerate(event_times):
                    results.append({
                        'target_alt': alt_target,
                        'time_utc': t.to_datetime(timezone.utc),
                        'actual_alt': exact_coo_altaz.alt.deg[i],
                        'az': exact_coo_altaz.az.deg[i],
                        'ra': exact_coo_icrs.ra.deg[i],
                        'dec': exact_coo_icrs.dec.deg[i],
                        'body': 'Sun'
                    })

        results.sort(key=lambda x: x['time_utc'])
        return results

    def get_ephemeris(self, times: Union[List[Time], Time]) -> List[Dict]:
        t = Time(times)
        # Handle single scalar time vs list of times
        is_scalar = t.isscalar
        if is_scalar:
            t = Time([t])

        frame = AltAz(obstime=t, location=self.location)
        sun_altaz = get_body("sun", t, location=self.location).transform_to(frame)
        sun_icrs = get_body("sun", t, location=self.location)

        data = []
        for i in range(len(t)):
            data.append({
                'time_utc': t[i].to_datetime(timezone.utc),
                'alt': sun_altaz[i].alt.deg,
                'az': sun_altaz[i].az.deg,
                'ra': sun_icrs[i].ra.deg,
                'dec': sun_icrs[i].dec.deg,
                'body': 'Sun'
            })
        return data


class Moon(CelestialBody):
    """
    Class for Lunar calculations, including phase.
    """

    def get_events_by_altitude(self, altitudes_deg: List[float], start_time: Optional[Time] = None) -> List[Dict]:
        if start_time is None:
            start_time = Time.now()

        times_grid = self._get_time_grid(start_time)
        frame = AltAz(obstime=times_grid, location=self.location)

        # Changed get_moon to get_body('moon', ...)
        moon_coo = get_body("moon", times_grid, location=self.location).transform_to(frame)

        results = []
        for alt_target in altitudes_deg:
            event_times = self._find_altitude_crossings(alt_target, times_grid, moon_coo.alt)

            if len(event_times) > 0:
                frame_exact = AltAz(obstime=event_times, location=self.location)
                exact_coo_altaz = get_body("moon", event_times, location=self.location).transform_to(frame_exact)
                exact_coo_icrs = get_body("moon", event_times, location=self.location)
                phases = moon_illumination(event_times)

                for i, t in enumerate(event_times):
                    results.append({
                        'target_alt': alt_target,
                        'time_utc': t.to_datetime(timezone.utc),
                        'actual_alt': exact_coo_altaz.alt.deg[i],
                        'az': exact_coo_altaz.az.deg[i],
                        'ra': exact_coo_icrs.ra.deg[i],
                        'dec': exact_coo_icrs.dec.deg[i],
                        'phase': phases[i],
                        'body': 'Moon'
                    })
        results.sort(key=lambda x: x['time_utc'])
        return results

    def get_ephemeris(self, times: Union[List[Time], Time]) -> List[Dict]:
        t = Time(times)
        is_scalar = t.isscalar
        if is_scalar:
            t = Time([t])

        frame = AltAz(obstime=t, location=self.location)
        moon_altaz = get_body("moon", t, location=self.location).transform_to(frame)
        moon_icrs = get_body("moon", t, location=self.location)
        phases = moon_illumination(t)

        data = []
        for i in range(len(t)):
            data.append({
                'time_utc': t[i].to_datetime(timezone.utc),
                'alt': moon_altaz[i].alt.deg,
                'az': moon_altaz[i].az.deg,
                'ra': moon_icrs[i].ra.deg,
                'dec': moon_icrs[i].dec.deg,
                'phase': phases[i],
                'body': 'Moon'
            })
        return data


class Star(CelestialBody):
    """
    Class for a single Star. RA/Dec are constant.
    """

    def __init__(self, location: EarthLocation, ra: float | str, dec: float | str, name: str = "Star"):
        super().__init__(location)
        ra_deg = ra_to_decimal(ra)
        dec_deg = dec_to_decimal(dec)
        self.coord = SkyCoord(ra=ra_deg * u.deg, dec=dec_deg * u.deg, frame='icrs')
        self.name = name

    def get_events_by_altitude(self, altitudes_deg: List[float], start_time: Optional[Time] = None) -> List[Dict]:
        if start_time is None:
            start_time = Time.now()

        times_grid = self._get_time_grid(start_time)
        frame = AltAz(obstime=times_grid, location=self.location)
        # Transform constant SkyCoord to AltAz over the time grid
        star_altaz = self.coord.transform_to(frame)

        results = []
        for alt_target in altitudes_deg:
            event_times = self._find_altitude_crossings(alt_target, times_grid, star_altaz.alt)

            if len(event_times) > 0:
                frame_exact = AltAz(obstime=event_times, location=self.location)
                exact_coo = self.coord.transform_to(frame_exact)

                for i, t in enumerate(event_times):
                    results.append({
                        'target_alt': alt_target,
                        'time_utc': t.to_datetime(timezone.utc),
                        'actual_alt': exact_coo.alt.deg[i],
                        'az': exact_coo.az.deg[i],
                        'ra': self.coord.ra.deg,
                        'dec': self.coord.dec.deg,
                        'body': self.name
                    })
        results.sort(key=lambda x: x['time_utc'])
        return results

    def get_ephemeris(self, times: Union[List[Time], Time]) -> List[Dict]:
        t = Time(times)
        is_scalar = t.isscalar
        if is_scalar:
            t = Time([t])

        frame = AltAz(obstime=t, location=self.location)
        star_altaz = self.coord.transform_to(frame)

        data = []
        for i in range(len(t)):
            data.append({
                'time_utc': t[i].to_datetime(timezone.utc),
                'alt': star_altaz[i].alt.deg,
                'az': star_altaz[i].az.deg,
                'ra': self.coord.ra.deg,
                'dec': self.coord.dec.deg,
                'body': self.name
            })
        return data


class Stars(CelestialBody):
    """
    Class for multiple stars, using vectorized calculations.
    """

    def __init__(self, location: EarthLocation, stars_list: List[Dict]):
        """
        :param stars_list: List of dicts [{'id': 'Sirius', 'ra': 101.28, 'dec': -16.7}, ...]
        """
        super().__init__(location)
        self.ids = [s['id'] for s in stars_list]
        ras = [s['ra'] for s in stars_list] * u.deg
        decs = [s['dec'] for s in stars_list] * u.deg
        # Vectorized SkyCoord
        self.coords = SkyCoord(ra=ras, dec=decs, frame='icrs')

    def get_events_by_altitude(self, altitudes_deg: List[float], start_time: Optional[Time] = None) -> Dict[
        str, List[Dict]]:
        if start_time is None:
            start_time = Time.now()

        times_grid = self._get_time_grid(start_time)
        frame = AltAz(obstime=times_grid, location=self.location)

        full_results = {}

        # Iterate over stars.
        for idx, star_id in enumerate(self.ids):
            single_star = self.coords[idx]
            star_altaz_over_time = single_star.transform_to(frame)

            star_events = []
            for alt_target in altitudes_deg:
                event_times = self._find_altitude_crossings(alt_target, times_grid, star_altaz_over_time.alt)

                if len(event_times) > 0:
                    frame_exact = AltAz(obstime=event_times, location=self.location)
                    exact_coo = single_star.transform_to(frame_exact)

                    for i, t in enumerate(event_times):
                        star_events.append({
                            'target_alt': alt_target,
                            'time_utc': t.to_datetime(timezone.utc),
                            'actual_alt': exact_coo.alt.deg[i],
                            'az': exact_coo.az.deg[i],
                            'ra': single_star.ra.deg,
                            'dec': single_star.dec.deg,
                            'body': star_id
                        })
            star_events.sort(key=lambda x: x['time_utc'])
            full_results[star_id] = star_events

        return full_results

    def get_ephemeris(self, times: Union[List[Time], Time]) -> Dict[str, List[Dict]]:
        t = Time(times)
        is_scalar = t.isscalar
        if is_scalar:
            t = Time([t])

        results = {sid: [] for sid in self.ids}

        # Iterate over time steps
        for ti in t:
            frame_i = AltAz(obstime=ti, location=self.location)
            # Transform all stars for this specific time
            current_altaz = self.coords.transform_to(frame_i)

            for idx, sid in enumerate(self.ids):
                results[sid].append({
                    'time_utc': ti.to_datetime(timezone.utc),
                    'alt': current_altaz[idx].alt.deg,
                    'az': current_altaz[idx].az.deg,
                    'ra': self.coords[idx].ra.deg,
                    'dec': self.coords[idx].dec.deg,
                    'body': sid
                })

        return results


# ==========================================
# CLI Implementation
# ==========================================

def parse_iso_time(time_str):
    """Parses a time string or returns current time if None."""
    if not time_str:
        return Time.now()
    try:
        return Time(time_str, format='isot', scale='utc')
    except Exception:
        # Try simplified format if full ISO fails
        try:
            return Time(time_str, format='iso', scale='utc')
        except Exception as e:
            console.print(f"[bold red]Error parsing time '{time_str}': {e}[/bold red]")
            sys.exit(1)


def print_events(events_list, title="Events"):
    """Pretty prints a list of event dictionaries."""
    table = Table(title=title, box=box.ROUNDED)
    table.add_column("Body", style="cyan")
    table.add_column("Target Alt (°)", justify="right")
    table.add_column("UTC Time", style="green")
    table.add_column("Actual Alt (°)", justify="right")
    table.add_column("Azimuth (°)", justify="right")
    table.add_column("RA (°)", justify="right")
    table.add_column("Dec (°)", justify="right")

    if events_list and 'phase' in events_list[0]:
        table.add_column("Phase", justify="right")

    now = datetime.now(timezone.utc)
    for e in events_list:
        row = [
            e['body'],
            f"{e['target_alt']:.1f}",
            f"{e['time_utc'].strftime('%Y-%m-%d %H:%M:%S')} "
            f"(in {humanize.precisedelta(now - e['time_utc'], format='%0.0f')})",
            f"{e['actual_alt']:.2f}",
            f"{e['az']:.2f}",
            f"{e['ra']:.2f}",
            f"{e['dec']:.2f}"
        ]
        if 'phase' in e:
            row.append(f"{e['phase']:.2%}")

        table.add_row(*row)

    if not events_list:
        console.print(f"[yellow]No events found for {title}[/yellow]")
    else:
        console.print(table)


def print_ephemeris(ephem_list, title="Ephemeris"):
    """Pretty prints a list of position dictionaries."""
    table = Table(title=title, box=box.ROUNDED)
    table.add_column("Body", style="cyan")
    table.add_column("UTC Time", style="green")
    table.add_column("Altitude (°)", justify="right")
    table.add_column("Azimuth (°)", justify="right")
    table.add_column("RA (°)", justify="right")
    table.add_column("Dec (°)", justify="right")

    if ephem_list and 'phase' in ephem_list[0]:
        table.add_column("Phase", justify="right")

    for e in ephem_list:
        row = [
            e['body'],
            e['time_utc'].strftime('%Y-%m-%d %H:%M:%S'),
            f"{e['alt']:.2f}",
            f"{e['az']:.2f}",
            f"{e['ra']:.2f}",
            f"{e['dec']:.2f}"
        ]
        if 'phase' in e:
            row.append(f"{e['phase']:.2%}")
        table.add_row(*row)

    console.print(table)


def main():
    parser = argparse.ArgumentParser(description="Celestial Object Calculator (Sun, Moon, Stars)")

    # Global Arguments
    parser.add_argument("--lat", type=float, default=-24.59866, help="Observer Latitude (deg). Default: OCM")
    parser.add_argument("--lon", type=float, default=-70.20128, help="Observer Longitude (deg). Default: OCM")
    parser.add_argument("--height", type=float, default=0, help="Observer Elevation (m). Default: 0")
    parser.add_argument("-s", "--site", type=str, help="Predefined site name (overrides lat/lon/height)")

    subparsers = parser.add_subparsers(dest="command", help="Celestial Body")

    # --- SUN ---
    sun_parser = subparsers.add_parser("sun", help="Sun operations")
    sun_sub = sun_parser.add_subparsers(dest="action")

    # Sun Events
    sun_evt = sun_sub.add_parser("events", help="Find times for altitudes")
    sun_evt.add_argument("altitudes", type=float, nargs="+", help="List of altitudes to check (e.g., -6 0 10)")
    sun_evt.add_argument("--start", type=str, help="Start time ISO (YYYY-MM-DD HH:MM:SS). Default: Now")

    # Sun Ephem
    sun_pos = sun_sub.add_parser("pos", help="Get position at specific times")
    sun_pos.add_argument("times", type=str, nargs="+", help="List of ISO times")

    # --- MOON ---
    moon_parser = subparsers.add_parser("moon", help="Moon operations")
    moon_sub = moon_parser.add_subparsers(dest="action")

    # Moon Events
    moon_evt = moon_sub.add_parser("events", help="Find times for altitudes")
    moon_evt.add_argument("altitudes", type=float, nargs="+", help="List of altitudes")
    moon_evt.add_argument("--start", type=str, help="Start time ISO")

    # Moon Ephem
    moon_pos = moon_sub.add_parser("pos", help="Get position at specific times")
    moon_pos.add_argument("times", type=str, nargs="+", help="List of ISO times")

    # --- STAR ---
    star_parser = subparsers.add_parser("star", help="Single Star operations")
    star_parser.add_argument("--ra", type=str, required=True, help="Right Ascension (deg or sexagesimal)")
    star_parser.add_argument("--dec", type=str, required=True, help="Declination (deg or sexagesimal)")
    star_parser.add_argument("--name", type=str, default="Star", help="Star Name")
    star_sub = star_parser.add_subparsers(dest="action")

    # Star Events
    star_evt = star_sub.add_parser("events", help="Find times for altitudes")
    star_evt.add_argument("altitudes", type=float, nargs="+", help="List of altitudes")
    star_evt.add_argument("--start", type=str, help="Start time ISO")

    # Star Ephem
    star_pos = star_sub.add_parser("pos", help="Get position at specific times")
    star_pos.add_argument("times", type=str, nargs="+", help="List of ISO times")

    # --- STARS (List) ---
    stars_parser = subparsers.add_parser("stars", help="Multiple Stars operations from file")
    stars_parser.add_argument("--file", type=str, help="File with columns: ID RA DEC (space separated, # comments allowed)")
    stars_sub = stars_parser.add_subparsers(dest="action")

    # Stars Events
    stars_evt = stars_sub.add_parser("events", help="Find times for altitudes")
    stars_evt.add_argument("altitudes", type=float, nargs="+", help="List of altitudes")
    stars_evt.add_argument("--start", type=str, help="Start time ISO")

    # Stars Ephem
    stars_pos = stars_sub.add_parser("pos", help="Get position at specific times")
    stars_pos.add_argument("times", type=str, nargs="+", help="List of ISO times")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    # Initialize Location
    if args.site:
        try:
            loc = EarthLocation.of_site(args.site)
        except Exception as UnknownSiteException:
            console.print(f"[bold red]Unknown site for astropy-data:[/bold red] {args.site}")
            sys.exit(1)
        console.print(f"[bold blue]Observer Site:[/bold blue] {args.site} Lat {loc.lat.deg}, Lon {loc.lon.deg}")
    else:
        loc = EarthLocation.from_geodetic(lat=args.lat * u.deg, lon=args.lon * u.deg, height=args.height * u.m)
        console.print(f"[bold blue]Observer:[/bold blue] Lat {args.lat}, Lon {args.lon}")

    # Helper to load stars
    def load_stars():
        if args.file:
            loaded_stars = []
            try:
                with open(args.file, 'r') as f:
                    for line_num, line in enumerate(f, 1):
                        # Strip whitespace and ignore comments or empty lines
                        line = line.strip()
                        if not line or line.startswith('#'):
                            continue

                        # Split by any whitespace (space or tabs)
                        parts = line.split()

                        if len(parts) >= 3:
                            # Assumes format: ID RA DEC
                            loaded_stars.append({
                                'id': parts[0],
                                'ra': ra_to_decimal(parts[1]),
                                'dec': dec_to_decimal(parts[2])
                            })
                        else:
                            console.print(f"[yellow]Skipping malformed line {line_num}: {line}[/yellow]")
                return loaded_stars
            except Exception as e:
                console.print(f"[bold red]Error loading CSV:[/bold red] {e}")
                sys.exit(1)
        else:
            # Default demo stars
            console.print("[dim]No file provided, using demo stars (Vega, Sirius).[/dim]")
            return [
                {'id': 'Vega', 'ra': 279.23, 'dec': 38.78},
                {'id': 'Sirius', 'ra': 101.28, 'dec': -16.71}
            ]

    # Logic Dispatch
    try:
        if args.command == "sun":
            body = Sun(loc)
            if args.action == "events":
                start_t = parse_iso_time(args.start)
                events = body.get_events_by_altitude(args.altitudes, start_t)
                print_events(events, title="Sun Events (Next 24h)")
            elif args.action == "pos":
                t_list = [parse_iso_time(t) for t in args.times]
                ephem = body.get_ephemeris(t_list)
                print_ephemeris(ephem, title="Sun Positions")

        elif args.command == "moon":
            body = Moon(loc)
            if args.action == "events":
                start_t = parse_iso_time(args.start)
                events = body.get_events_by_altitude(args.altitudes, start_t)
                print_events(events, title="Moon Events (Next 24h)")
            elif args.action == "pos":
                t_list = [parse_iso_time(t) for t in args.times]
                ephem = body.get_ephemeris(t_list)
                print_ephemeris(ephem, title="Moon Positions")

        elif args.command == "star":
            body = Star(loc, args.ra, args.dec, args.name)
            if args.action == "events":
                start_t = parse_iso_time(args.start)
                events = body.get_events_by_altitude(args.altitudes, start_t)
                print_events(events, title=f"{args.name} Events (Next 24h)")
            elif args.action == "pos":
                t_list = [parse_iso_time(t) for t in args.times]
                ephem = body.get_ephemeris(t_list)
                print_ephemeris(ephem, title=f"{args.name} Positions")

        elif args.command == "stars":
            s_list = load_stars()
            body = Stars(loc, s_list)
            if args.action == "events":
                start_t = parse_iso_time(args.start)
                results_dict = body.get_events_by_altitude(args.altitudes, start_t)
                for sid, events in results_dict.items():
                    print_events(events, title=f"Events for {sid}")
            elif args.action == "pos":
                t_list = [parse_iso_time(t) for t in args.times]
                results_dict = body.get_ephemeris(t_list)
                for sid, ephem in results_dict.items():
                    print_ephemeris(ephem, title=f"Positions for {sid}")

    except NotImplementedError:
        console.print("[bold red]Action not implemented yet.[/bold red]")
    except Exception as e:
        console.print(f"[bold red]An unexpected error occurred:[/bold red] {e}")
        # import traceback; traceback.print_exc() # Uncomment for debugging


if __name__ == "__main__":
    main()