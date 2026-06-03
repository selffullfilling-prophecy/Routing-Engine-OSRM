from __future__ import annotations

from typing import Any

import requests


class OSRMClient:
    def __init__(self, base_url: str, timeout_seconds: int = 30) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    @staticmethod
    def _format_coordinate(lon: float, lat: float) -> str:
        return f"{lon},{lat}"

    @classmethod
    def _format_coordinates(cls, points: list[dict[str, Any]]) -> str:
        return ";".join(cls._format_coordinate(point["lon"], point["lat"]) for point in points)

    def health_check(self) -> bool:
        try:
            response = requests.get(self.base_url, timeout=self.timeout_seconds)
            return response.status_code < 500
        except requests.RequestException:
            return False

    def route(
        self,
        source_lon: float,
        source_lat: float,
        target_lon: float,
        target_lat: float,
        overview: str = "false",
    ) -> dict[str, Any]:
        coordinates = ";".join(
            [
                self._format_coordinate(source_lon, source_lat),
                self._format_coordinate(target_lon, target_lat),
            ]
        )
        url = f"{self.base_url}/route/v1/driving/{coordinates}"
        try:
            response = requests.get(url, params={"overview": overview}, timeout=self.timeout_seconds)
            if response.status_code != 200:
                return {"status": "error", "code": "HTTPError", "error": f"HTTP {response.status_code}"}
            payload = response.json()
        except requests.Timeout:
            return {"status": "error", "code": "Timeout", "error": "OSRM request timed out"}
        except requests.RequestException as exc:
            return {"status": "error", "code": "ConnectionError", "error": str(exc)}
        except ValueError as exc:
            return {"status": "error", "code": "InvalidJSON", "error": str(exc)}

        if payload.get("code") != "Ok":
            return {"status": "error", "code": payload.get("code", "OSRMError"), "error": payload.get("message")}

        routes = payload.get("routes") or []
        if not routes:
            return {"status": "error", "code": "NoRoute", "error": "OSRM returned no routes"}

        first_route = routes[0]
        distance = first_route.get("distance")
        duration = first_route.get("duration")
        if distance is None or duration is None:
            return {"status": "error", "code": "NullRouteMetric", "error": "Route distance or duration is null"}

        return {
            "status": "success",
            "code": payload.get("code"),
            "distance": distance,
            "duration": duration,
            "raw": payload,
        }

    def table(self, sources: list[dict[str, Any]], destinations: list[dict[str, Any]]) -> dict[str, Any]:
        if not sources or not destinations:
            return {"status": "error", "code": "EmptyInput", "error": "Sources and destinations are required"}

        points = sources + destinations
        coordinates = self._format_coordinates(points)
        source_indexes = ";".join(str(index) for index in range(len(sources)))
        destination_offset = len(sources)
        destination_indexes = ";".join(
            str(destination_offset + index) for index in range(len(destinations))
        )
        url = f"{self.base_url}/table/v1/driving/{coordinates}"
        params = {
            "sources": source_indexes,
            "destinations": destination_indexes,
            "annotations": "duration,distance",
        }

        try:
            response = requests.get(url, params=params, timeout=self.timeout_seconds)
            if response.status_code != 200:
                return {"status": "error", "code": "HTTPError", "error": f"HTTP {response.status_code}"}
            payload = response.json()
        except requests.Timeout:
            return {"status": "error", "code": "Timeout", "error": "OSRM table request timed out"}
        except requests.RequestException as exc:
            return {"status": "error", "code": "ConnectionError", "error": str(exc)}
        except ValueError as exc:
            return {"status": "error", "code": "InvalidJSON", "error": str(exc)}

        if payload.get("code") != "Ok":
            return {
                "status": "error",
                "code": payload.get("code", "OSRMError"),
                "error": payload.get("message", "OSRM table request failed"),
                "raw": payload,
            }

        durations = payload.get("durations")
        distances = payload.get("distances")
        if durations is None or distances is None:
            return {
                "status": "error",
                "code": "MissingAnnotations",
                "error": "OSRM table response is missing durations or distances",
                "raw": payload,
            }

        return {"status": "success", "code": payload.get("code"), "raw": payload}

