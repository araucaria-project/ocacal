import pytest
import numpy as np
from astropy.time import Time
from astropy.coordinates import EarthLocation
import astropy.units as u
from datetime import datetime, timedelta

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
# Tests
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
    assert np.isclose(item['ra'], ra, atol=0.01)
    assert np.isclose(item['dec'], dec, atol=0.01)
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
    assert np.isclose(results['StarA'][0]['ra'], 100.0)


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