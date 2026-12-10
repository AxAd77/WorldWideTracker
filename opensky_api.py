"""Small standard-library client for current OpenSky aircraft positions."""

import json
import math
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


API_URL = "https://opensky-network.org/api/states/all"
DEFAULT_TIMEOUT = 20


class OpenSkyAPIError(RuntimeError):
    """Raised when OpenSky returns an unusable response or cannot be reached."""


def _validate_bounds(lamin, lomin, lamax, lomax):
    bounds = (lamin, lomin, lamax, lomax)
    provided = tuple(value is not None for value in bounds)
    if any(provided) and not all(provided):
        raise ValueError("Provide all four geographic bounds or none of them")
    if not any(provided):
        return None

    limits = ((lamin, -90, 90), (lamax, -90, 90), (lomin, -180, 180), (lomax, -180, 180))
    for value, minimum, maximum in limits:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Geographic bounds must be numbers")
        if not math.isfinite(value) or not minimum <= value <= maximum:
            raise ValueError("Geographic bounds are outside valid latitude/longitude ranges")
    if lamin >= lamax or lomin >= lomax:
        raise ValueError("Lower geographic bounds must be smaller than upper bounds")

    return {"lamin": lamin, "lomin": lomin, "lamax": lamax, "lomax": lomax}


def _has_valid_position(longitude, latitude):
    """Return whether coordinates are real finite WGS84 positions."""
    if isinstance(longitude, bool) or isinstance(latitude, bool):
        return False
    if not isinstance(longitude, (int, float)) or not isinstance(latitude, (int, float)):
        return False
    return (
        math.isfinite(longitude)
        and math.isfinite(latitude)
        and -180 <= longitude <= 180
        and -90 <= latitude <= 90
    )


def _state_to_aircraft(state):
    """Convert one positional OpenSky state vector into a named dictionary."""
    if not isinstance(state, list) or len(state) < 11:
        return None

    longitude = state[5]
    latitude = state[6]
    if not _has_valid_position(longitude, latitude):
        return None

    callsign = state[1]
    return {
        "icao24": state[0],
        "callsign": callsign.strip() if isinstance(callsign, str) else callsign,
        "origin_country": state[2],
        "longitude": longitude,
        "latitude": latitude,
        "altitude": state[7],
        "velocity": state[9],
        "heading": state[10],
    }


def get_aircraft_states(
    lamin=None,
    lomin=None,
    lamax=None,
    lomax=None,
    timeout=DEFAULT_TIMEOUT,
):
    """Fetch current aircraft with valid positions, optionally within a bounding box.

    OpenSky state vectors are returned as dictionaries with named fields. Vectors
    without valid longitude and latitude are omitted from this position list.
    HTTP/network and malformed-JSON failures are reported as ``OpenSkyAPIError``.
    """
    params = _validate_bounds(lamin, lomin, lamax, lomax)
    url = f"{API_URL}?{urlencode(params)}" if params is not None else API_URL
    request = Request(url, headers={"Accept": "application/json"})

    try:
        with urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise OpenSkyAPIError(f"OpenSky request failed with HTTP status {error.code}") from None
    except URLError as error:
        raise OpenSkyAPIError(f"OpenSky could not be reached: {error.reason}") from None
    except TimeoutError:
        raise OpenSkyAPIError("OpenSky request timed out") from None
    except OSError as error:
        raise OpenSkyAPIError(f"OpenSky network request failed: {error}") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise OpenSkyAPIError("OpenSky returned invalid JSON data") from None

    if not isinstance(payload, dict) or "states" not in payload:
        raise OpenSkyAPIError("OpenSky returned an unexpected response structure: missing states")
    if payload["states"] is not None and not isinstance(payload["states"], list):
        raise OpenSkyAPIError("OpenSky returned an unexpected response structure")

    states = payload.get("states") or []
    aircraft = []
    for state in states:
        converted = _state_to_aircraft(state)
        if converted is not None:
            aircraft.append(converted)
    return aircraft
