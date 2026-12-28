import json
from urllib.error import URLError
from urllib.parse import urlencode
from urllib.request import urlopen


ALBANY_LOCATION = "Albany, NY"
ALBANY_LAT = 42.6526
ALBANY_LON = -73.7562
OPEN_METEO_ENDPOINT = "https://api.open-meteo.com/v1/forecast"


class WeatherError(RuntimeError):
    """Raised when current weather cannot be loaded or parsed."""


def build_url(latitude=ALBANY_LAT, longitude=ALBANY_LON):
    params = urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,rain,precipitation",
            "temperature_unit": "fahrenheit",
        }
    )
    return f"{OPEN_METEO_ENDPOINT}?{params}"


def fetch_url(url, timeout=5):
    with urlopen(url, timeout=timeout) as response:
        return response.read().decode("utf-8")


def _is_number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def parse_weather(raw_json, location=ALBANY_LOCATION):
    try:
        data = json.loads(raw_json)
    except (TypeError, json.JSONDecodeError) as error:
        raise WeatherError("Weather service returned invalid JSON.") from error

    if not isinstance(data, dict) or not isinstance(data.get("current"), dict):
        raise WeatherError("Weather data is missing current conditions.")

    current = data["current"]
    temp_f = current.get("temperature_2m")
    if not _is_number(temp_f):
        raise WeatherError("Weather data is missing temperature_2m.")

    if "rain" not in current and "precipitation" not in current:
        raise WeatherError("Weather data is missing rain information.")

    rain = current.get("rain", 0)
    precipitation = current.get("precipitation", 0)
    if not _is_number(rain) or not _is_number(precipitation):
        raise WeatherError("Weather data has invalid rain values.")

    return {
        "temp_f": float(temp_f),
        "raining": rain > 0 or precipitation > 0,
        "location": location,
    }


def get_weather(
    location=ALBANY_LOCATION,
    latitude=ALBANY_LAT,
    longitude=ALBANY_LON,
    fetcher=fetch_url,
):
    url = build_url(latitude, longitude)
    try:
        raw_json = fetcher(url)
    except (OSError, URLError) as error:
        raise WeatherError(f"Could not reach weather service: {error}") from error

    return parse_weather(raw_json, location=location)
