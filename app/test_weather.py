import json
from urllib.error import URLError

import pytest

from weather import (
    ALBANY_LOCATION,
    WeatherError,
    build_geocoding_url,
    build_url,
    get_weather,
    search_cities,
)


def make_payload(temp_f=58.2, rain=0.0, precipitation=0.0):
    return json.dumps(
        {
            "current": {
                "temperature_2m": temp_f,
                "rain": rain,
                "precipitation": precipitation,
            }
        }
    )


def test_build_url_requests_albany_fahrenheit_and_rain():
    url = build_url()
    assert "api.open-meteo.com/v1/forecast" in url
    assert "latitude=42.6526" in url
    assert "longitude=-73.7562" in url
    assert "temperature_unit=fahrenheit" in url
    assert "temperature_2m" in url
    assert "rain" in url


def test_get_weather_returns_dry_albany_weather():
    seen_urls = []

    def fake_fetcher(url):
        seen_urls.append(url)
        return make_payload(temp_f=58.2, rain=0.0, precipitation=0.0)

    result = get_weather(fetcher=fake_fetcher)

    assert len(seen_urls) == 1
    assert result == {
        "temp_f": 58.2,
        "raining": False,
        "location": ALBANY_LOCATION,
    }


def test_get_weather_detects_rain_from_rain_field():
    result = get_weather(fetcher=lambda _url: make_payload(temp_f=52.0, rain=0.4))
    assert result["raining"] is True
    assert result["temp_f"] == 52.0


def test_get_weather_detects_rain_from_precipitation_field():
    result = get_weather(
        fetcher=lambda _url: make_payload(temp_f=49.0, rain=0.0, precipitation=0.2)
    )
    assert result["raining"] is True


def test_get_weather_raises_weather_error_on_network_failure():
    def failing_fetcher(_url):
        raise URLError("offline")

    with pytest.raises(WeatherError, match="Could not reach weather service"):
        get_weather(fetcher=failing_fetcher)


def test_get_weather_raises_weather_error_on_invalid_json():
    with pytest.raises(WeatherError, match="invalid JSON"):
        get_weather(fetcher=lambda _url: "not json")


def test_get_weather_raises_weather_error_when_current_missing():
    with pytest.raises(WeatherError, match="missing current conditions"):
        get_weather(fetcher=lambda _url: json.dumps({}))


def test_get_weather_raises_weather_error_when_temperature_missing():
    payload = json.dumps({"current": {"rain": 0.0}})
    with pytest.raises(WeatherError, match="missing temperature_2m"):
        get_weather(fetcher=lambda _url: payload)


def test_get_weather_raises_weather_error_when_rain_missing():
    payload = json.dumps({"current": {"temperature_2m": 60.0}})
    with pytest.raises(WeatherError, match="missing rain information"):
        get_weather(fetcher=lambda _url: payload)


def test_build_geocoding_url_encodes_city():
    url = build_geocoding_url("New York")
    assert "geocoding-api.open-meteo.com/v1/search" in url
    assert "name=New+York" in url


def test_search_cities_returns_formatted_results():
    payload = json.dumps(
        {
            "results": [
                {
                    "name": "Boston",
                    "admin1": "Massachusetts",
                    "country": "United States",
                    "latitude": 42.3584,
                    "longitude": -71.0598,
                }
            ]
        }
    )

    results = search_cities("Boston", fetcher=lambda _url: payload)

    assert results == [
        {
            "name": "Boston",
            "region": "Massachusetts",
            "country": "United States",
            "label": "Boston, Massachusetts, United States",
            "lat": 42.3584,
            "lon": -71.0598,
        }
    ]


def test_search_cities_handles_empty_results_and_errors():
    assert search_cities("Nowhere", fetcher=lambda _url: "{}") == []

    with pytest.raises(WeatherError, match="City name is required"):
        search_cities("   ", fetcher=lambda _url: "{}")

    with pytest.raises(WeatherError, match="Could not search"):
        search_cities("Boston", fetcher=lambda _url: (_ for _ in ()).throw(URLError("offline")))
