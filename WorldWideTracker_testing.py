"""Tests for the global Open Waters statistics request."""

import json
from urllib.error import URLError

import pytest

import WorldWideTracker


class FakeResponse:
    """Provide response bytes without making a network request."""

    def __init__(self, body):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception, traceback):
        return False

    def read(self):
        return self.body


def install_response(monkeypatch, body):
    """Replace urlopen with a response containing the given bytes."""

    requested_urls = []

    def fake_urlopen(url, timeout):
        requested_urls.append(url)
        return FakeResponse(body)

    monkeypatch.setattr(WorldWideTracker, "urlopen", fake_urlopen)
    return requested_urls


def valid_stats():
    """Return a complete example matching the documented statistics shape."""

    return {
        "time": "2026-11-12T12:00:00Z",
        "vessels": {
            "total": 1200,
            "active": 85,
            "with_position": 80,
            "by_kind": {"vessel": 72, "aton": 5, "base": 2, "sar": 1},
            "last_24h": 300,
            "last_7d": 700,
            "last_30d": 1000,
        },
    }


def test_get_global_stats_returns_valid_data(monkeypatch):
    expected = valid_stats()
    requested_urls = install_response(
        monkeypatch,
        json.dumps(expected).encode("utf-8"),
    )

    result = WorldWideTracker.get_global_stats()

    assert result == expected
    assert requested_urls == [WorldWideTracker.STATS_API_URL]


@pytest.mark.parametrize("missing_window", ["last_24h", "last_7d", "last_30d"])
def test_get_global_stats_accepts_missing_time_windows(monkeypatch, missing_window):
    expected = valid_stats()
    del expected["vessels"][missing_window]
    install_response(monkeypatch, json.dumps(expected).encode("utf-8"))

    result = WorldWideTracker.get_global_stats()

    assert result == expected
    assert missing_window not in result["vessels"]


def test_get_global_stats_rejects_invalid_json(monkeypatch):
    install_response(monkeypatch, b"{not valid JSON")

    with pytest.raises(json.JSONDecodeError):
        WorldWideTracker.get_global_stats()


@pytest.mark.parametrize("body", [b"{}", b'{"vessels": null}', b'{"vessels": []}'])
def test_get_global_stats_requires_vessels_object(monkeypatch, body):
    install_response(monkeypatch, body)

    with pytest.raises(ValueError):
        WorldWideTracker.get_global_stats()


def test_get_global_stats_propagates_network_error(monkeypatch):
    def raise_url_error(url, timeout):
        raise URLError("simulated network failure")

    monkeypatch.setattr(WorldWideTracker, "urlopen", raise_url_error)

    with pytest.raises(URLError, match="simulated network failure"):
        WorldWideTracker.get_global_stats()
