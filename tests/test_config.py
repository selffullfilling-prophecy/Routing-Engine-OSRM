import pytest

from app.config import get_city_config, get_city_osrm_base_url


def test_load_city_config() -> None:
    config = get_city_config("hanoi")
    assert config["slug"] == "hanoi"
    assert config["osrm_port"] == 5001


def test_invalid_city_raises_error() -> None:
    with pytest.raises(ValueError):
        get_city_config("hue")


@pytest.mark.parametrize(
    ("city", "port"),
    [("hanoi", 5001), ("danang", 5002), ("hochiminh", 5003)],
)
def test_base_url_uses_expected_port(city: str, port: int) -> None:
    assert get_city_osrm_base_url(city) == f"http://127.0.0.1:{port}"

