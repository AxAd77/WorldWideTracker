"""Offline tests for the OpenSky REST client."""

import json
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlparse

import pytest

import opensky_api


class FakeResponse:
    """Context-manager response returning a predetermined body."""

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception, traceback):
        return False

    def read(self):
        return self.body


def state_vector(
    icao24="abc123",
    callsign=" TEST123 ",
    country="Germany",
    longitude=13.4,
    latitude=52.5,
    altitude=10000.0,
    velocity=230.5,
    heading=90.0,
):
    return [
        icao24, callsign, country, 1700000000, 1700000001,
        longitude, latitude, altitude, False, velocity, heading,
        0.0, None, altitude, "7700", False, 0,
    ]


def mock_response(monkeypatch, body):
    requests = []

    def fake_urlopen(request, timeout):
        requests.append((request, timeout))
        return FakeResponse(body)

    monkeypatch.setattr(opensky_api, "urlopen", fake_urlopen)
    return requests


def test_get_aircraft_states_converts_valid_position(monkeypatch):
    mock_response(monkeypatch, json.dumps({"time": 1700000000, "states": [state_vector()]}).encode())

    aircraft = opensky_api.get_aircraft_states()

    assert aircraft == [{
        "icao24": "abc123",
        "callsign": "TEST123",
        "origin_country": "Germany",
        "longitude": 13.4,
        "latitude": 52.5,
        "altitude": 10000.0,
        "velocity": 230.5,
        "heading": 90.0,
    }]


@pytest.mark.parametrize(
    "longitude,latitude",
    [(None, 52.5), (13.4, None), (181, 52.5), (13.4, -91), (float("nan"), 52.5)],
)
def test_get_aircraft_states_excludes_invalid_positions(monkeypatch, longitude, latitude):
    mock_response(
        monkeypatch,
        json.dumps({"states": [state_vector(longitude=longitude, latitude=latitude)]}).encode(),
    )

    assert opensky_api.get_aircraft_states() == []


@pytest.mark.parametrize("states", [[], None])
def test_get_aircraft_states_accepts_empty_response(monkeypatch, states):
    mock_response(monkeypatch, json.dumps({"time": 1700000000, "states": states}).encode())

    assert opensky_api.get_aircraft_states() == []


def test_get_aircraft_states_reports_invalid_json(monkeypatch):
    mock_response(monkeypatch, b"{not json")

    with pytest.raises(opensky_api.OpenSkyAPIError, match="invalid JSON"):
        opensky_api.get_aircraft_states()


def test_get_aircraft_states_reports_http_error(monkeypatch):
    def fail_with_http_error(request, timeout):
        raise HTTPError(request.full_url, 503, "Unavailable", {}, None)

    monkeypatch.setattr(opensky_api, "urlopen", fail_with_http_error)

    with pytest.raises(opensky_api.OpenSkyAPIError, match="HTTP status 503"):
        opensky_api.get_aircraft_states()


def test_get_aircraft_states_reports_timeout_as_api_error(monkeypatch):
    def fail_with_timeout(request, timeout):
        raise TimeoutError("simulated timeout")

    monkeypatch.setattr(opensky_api, "urlopen", fail_with_timeout)

    with pytest.raises(opensky_api.OpenSkyAPIError, match="timed out"):
        opensky_api.get_aircraft_states()


def test_get_aircraft_states_rejects_response_without_states(monkeypatch):
    mock_response(monkeypatch, b'{"time": 1700000000}')

    with pytest.raises(opensky_api.OpenSkyAPIError, match="missing states"):
        opensky_api.get_aircraft_states()


def test_get_aircraft_states_passes_geographic_bounds(monkeypatch):
    requests = mock_response(monkeypatch, b'{"states": []}')

    result = opensky_api.get_aircraft_states(lamin=45.0, lomin=5.0, lamax=48.0, lomax=11.0)

    assert result == []
    request, timeout = requests[0]
    assert urlparse(request.full_url).path == "/api/states/all"
    assert parse_qs(urlparse(request.full_url).query) == {
        "lamin": ["45.0"],
        "lomin": ["5.0"],
        "lamax": ["48.0"],
        "lomax": ["11.0"],
    }
    assert timeout == opensky_api.DEFAULT_TIMEOUT
