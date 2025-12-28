# /// script
# requires-python = ">=3.9"
# dependencies = [
#     "astropy",
#     "rich",
#     "humanize",
#     "pyaraucaria"
#     "python-dateutil"
# ]
# ///

import argparse
import sys
from datetime import datetime, timezone
from dateutil.parser import parse
from rich.console import Console
from rich.table import Table
from rich import box
import humanize

import astropy.units as u
from astropy.time import Time
from pyaraucaria.coordinates import ra_to_decimal, dec_to_decimal, EarthLocation
from pyaraucaria.ephemeris import Sun, Moon, Star, Stars

# Initialize Rich console for elegant output
console = Console()


def parse_iso_time(time_str):
    """Parses a time string or returns current time if None."""
    if not time_str:
        return datetime.now(timezone.utc)
    else:
        dt = parse(time_str)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt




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

    # Get current UTC time (aware) to match event times (aware)
    now = datetime.now(timezone.utc)

    for e in events_list:
        # e['time_utc'] is already a UTC-aware datetime
        delta_str = humanize.precisedelta(now - e['time_utc'], format='%0.0f')

        row = [
            e['body'],
            f"{e['target_alt']:.1f}",
            f"{e['time_utc'].strftime('%Y-%m-%d %H:%M:%S')} "
            f"(in {delta_str})",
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
    star_parser.add_argument("ra", type=str, help="Right Ascension (deg or sexagesimal)")
    star_parser.add_argument("dec", type=str, help="Declination (deg or sexagesimal)")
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
    stars_parser.add_argument("--file", type=str,
                              help="File with columns: ID RA DEC (space separated, # comments allowed)")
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
        console.print(f"[bold blue]Observer Site:[/bold blue] {args.site} Lat {loc.lat.deg:.4f}, Lon {loc.lon.deg:.4f}, Elev {loc.height.to(u.m).value:.1f} m")
    else:
        loc = EarthLocation.from_geodetic(lat=args.lat * u.deg, lon=args.lon * u.deg, height=args.height * u.m)
        console.print(f"[bold blue]Observer:[/bold blue] Lat {args.lat:.4f}, Lon {args.lon:.4f}, Elev {args.height:.1f} m")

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