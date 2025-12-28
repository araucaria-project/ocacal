import pytest
from astropy.time import Time
from astropy.coordinates import EarthLocation
import astropy.units as u

# Import the library classes
# Note: Since ocacal.py is in the root, pytest handles the path,
# but usually acts better if installed in editable mode (`uv sync`).
from ocacal import Sun, Moon, Star, Stars


# ==========================================
# Fixtures (Setup)
# ==========================================

@pytest.fixture
def location():
    """Returns the location of OCA Observatory (or generic approximation)."""
    return EarthLocation(lat=-24.6 * u.deg, lon=-70.2 * u.deg, height=2800 * u.m)


@pytest.fixture
def now():
    """Returns a fixed time for reproducible tests."""
    return Time("2024-05-20 12:00:00", scale='utc')

# ==========================================
# Utility Functions
# ==========================================

def isclose(a, b, atol=1e-6):
    """Helper to compare floating point values."""
    return abs(a - b) < atol

# ==========================================
# Tests (Existing)
# ==========================================

def test_sun_ephemeris_structure(location, now):
    """Check if Sun ephemeris returns correct keys and data types."""
    sun = Sun(location)

    # Test for a single time
    result = sun.get_ephemeris(now)
    assert len(result) == 1
    item = result[0]

    expected_keys = {'time_utc', 'alt', 'az', 'ra', 'dec', 'body'}
    assert expected_keys.issubset(item.keys())
    assert item['body'] == 'Sun'
    assert isinstance(item['alt'], float)

    # Basic sanity check: At 12:00 UTC in Chile (May), Sun should be visible (Alt > 0)
    # 12:00 UTC is roughly 8:00 AM in Chile.
    assert item['alt'] > 0


def test_sun_events(location):
    """Check if Sun events (sunset/sunrise) are found."""
    sun = Sun(location)
    start_time = Time("2024-01-01 12:00:00")  # Summer in southern hemisphere

    # Check for horizon crossing (0 degrees)
    events = sun.get_events_by_altitude([0], start_time=start_time)

    # In 24h there should be at least a sunset and a sunrise
    assert len(events) >= 2

    for event in events:
        assert event['target_alt'] == 0
        # The actual found altitude should be very close to 0
        assert abs(event['actual_alt']) < 0.1


def test_moon_phase(location, now):
    """Check if Moon calculations include phase."""
    moon = Moon(location)
    result = moon.get_ephemeris(now)

    assert 'phase' in result[0]
    phase = result[0]['phase']
    assert 0.0 <= phase <= 1.0


def test_single_star_coords(location, now):
    """Check if a single Star preserves its RA/Dec and calculates Alt/Az."""
    # Sirius coordinates
    ra = 101.28
    dec = -16.71
    sirius = Star(location, ra=ra, dec=dec, name="Sirius")

    result = sirius.get_ephemeris(now)
    item = result[0]

    # RA/Dec should be effectively constant (ignoring minor precession differences if strictly J2000 vs current)
    # We check if they are close to input
    assert isclose(item['ra'], ra, atol=0.01)
    assert isclose(item['dec'], dec, atol=0.01)
    assert item['body'] == "Sirius"


def test_multiple_stars_vectorization(location, now):
    """Check if the Stars class handles multiple targets correctly."""
    catalog = [
        {'id': 'StarA', 'ra': 100.0, 'dec': -10.0},
        {'id': 'StarB', 'ra': 200.0, 'dec': 45.0}
    ]
    stars = Stars(location, catalog)

    # Get positions for 2 timestamps
    times = now + [0, 1] * u.hour
    results = stars.get_ephemeris(times)

    # Check structure
    assert 'StarA' in results
    assert 'StarB' in results
    assert len(results['StarA']) == 2

    # Check values
    assert results['StarA'][0]['body'] == 'StarA'
    assert isclose(results['StarA'][0]['ra'], 100.0)


def test_events_empty_for_impossible_altitude(location):
    """Check that asking for an impossible altitude returns an empty list."""
    sun = Sun(location)
    start_time = Time.now()

    # Sun never reaches 90 degrees (zenith) at -24 latitude
    # (It reaches max ~89 in tropics, but let's take 95 to be sure)
    events = sun.get_events_by_altitude([95], start_time=start_time)

    assert isinstance(events, list)
    assert len(events) == 0


def test_interpolation_accuracy(location):
    """Verify that the event finder is reasonably precise."""
    # Create a synthetic case or just check Sun at 0
    # If the solver says Sun is at 0 deg at time T,
    # calculating exact position at T should yield ~0 deg.

    sun = Sun(location)
    start_time = Time("2024-03-20 10:00:00")  # Equinox approx

    events = sun.get_events_by_altitude([0], start_time=start_time)

    if events:
        first_event = events[0]
        # The 'actual_alt' in the event dict comes from an exact recalculation
        assert abs(first_event['actual_alt']) < 0.01
        assert abs(first_event['actual_alt'] - first_event['target_alt']) < 0.01


# ==========================================
# New Tests for Pyaraucaria Integration
# ==========================================

def test_pyaraucaria_dependency_exists():
    """Sanity check: ensure pyaraucaria functions are importable and working."""
    from pyaraucaria.coordinates import ra_to_decimal, dec_to_decimal
    # Simple check: 12h = 180 degrees
    assert ra_to_decimal("12:00:00") == 180.0
    assert dec_to_decimal("00:00:00") == 0.0


def test_star_sexagesimal_colon(location):
    """
    Test initializing Star with 'HH:MM:SS' strings.
    Using Sirius as example: ~ 06h 45m 09s, -16d 42m 58s.
    Expected degrees approx: 101.287, -16.716
    """
    # Note: Exact values depend on epoch, but we check if string parsing works mathematically.
    # 06:45:09 = 6.7525 hours * 15 = 101.2875 deg
    # -16:42:58 = -(16 + 42/60 + 58/3600) = -16.7161 deg

    star = Star(location, ra="06:45:09", dec="-16:42:58", name="Sirius_Str")

    assert isclose(star.coord.ra.deg, 101.2875, atol=0.001)
    assert isclose(star.coord.dec.deg, -16.7161, atol=0.001)


def test_star_sexagesimal_space(location):
    """
    Test initializing Star with space-separated strings 'HH MM SS'.
    This validates pyaraucaria's robust parsing capabilities.
    """
    # Vega: 18 36 56 | +38 47 01
    # 18.61555 h * 15 = 279.2333 deg
    # 38.7836 deg

    star = Star(location, ra="18 36 56", dec="+38 47 01", name="Vega_Space")

    assert isclose(star.coord.ra.deg, 279.2333, atol=0.001)
    assert isclose(star.coord.dec.deg, 38.7836, atol=0.001)


def test_star_mixed_input_types(location):
    """
    Ensure Star class can handle both floats (legacy/API) and strings transparently.
    """
    # Case 1: Floats
    s_float = Star(location, ra=180.0, dec=0.0)
    assert s_float.coord.ra.deg == 180.0

    # Case 2: Strings (12h = 180deg)
    s_str = Star(location, ra="12:00:00", dec="00:00:00")
    assert s_str.coord.ra.deg == 180.0

    # They should be identical
    assert isclose(s_float.coord.ra.deg, s_str.coord.ra.deg)