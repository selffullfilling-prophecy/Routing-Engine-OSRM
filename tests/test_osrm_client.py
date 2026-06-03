from __future__ import annotations

import requests

from app.clients.osrm_client import OSRMClient


class DummyResponse:
    def __init__(self, status_code: int, payload: dict) -> None:
        self.status_code = status_code
        self.payload = payload

    def json(self) -> dict:
        return self.payload


def test_table_uses_lon_lat_coordinate_order(monkeypatch) -> None:
    captured = {}

    def fake_get(url, params, timeout):
        captured["url"] = url
        captured["params"] = params
        return DummyResponse(200, {"code": "Ok", "durations": [[1.0]], "distances": [[10.0]]})

    monkeypatch.setattr(requests, "get", fake_get)
    client = OSRMClient("http://localhost:5001")
    response = client.table(
        sources=[{"id": "a", "lat": 21.0, "lon": 105.8}],
        destinations=[{"id": "b", "lat": 21.1, "lon": 105.9}],
    )

    assert response["status"] == "success"
    assert "/105.8,21.0;105.9,21.1" in captured["url"]
    assert captured["params"]["sources"] == "0"
    assert captured["params"]["destinations"] == "1"


def test_timeout_does_not_crash(monkeypatch) -> None:
    def fake_get(url, params=None, timeout=None):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(requests, "get", fake_get)
    client = OSRMClient("http://localhost:5001", timeout_seconds=1)

    response = client.table(
        sources=[{"id": "a", "lat": 21.0, "lon": 105.8}],
        destinations=[{"id": "b", "lat": 21.1, "lon": 105.9}],
    )

    assert response["status"] == "error"
    assert response["code"] == "Timeout"

