import base64
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from closet import CATEGORIES, clean_mode


DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

TAGGER_PROMPT = (
    "Look at this clothing item photo and reply with ONLY a JSON object "
    "containing these keys: "
    '"name" (short human-readable item name), '
    f'"category" (one of: {", ".join(CATEGORIES)}), '
    '"color" (single main lowercase color word such as black, white, blue, red, gray, navy, beige), '
    '"season" (lowercase: summer, winter, fall, spring, or all), '
    '"modes" (list of 1 to 3 lowercase occasions such as casual, school, business, formal, gym, party, date night, vacation).'
)


class TaggerError(RuntimeError):
    """Raised when photo scanning fails or cannot return valid suggestions."""

    def __init__(self, message, status_code=502):
        super().__init__(message)
        self.status_code = status_code


def _extract_gemini_text(payload):
    if not isinstance(payload, dict):
        raise TaggerError("AI response was not valid JSON.", status_code=502)
    candidates = payload.get("candidates")
    if not isinstance(candidates, list) or not candidates:
        raise TaggerError("AI did not return any suggestions.", status_code=502)
    content = candidates[0].get("content", {})
    parts = content.get("parts")
    if not isinstance(parts, list) or not parts:
        raise TaggerError("AI response was empty.", status_code=502)
    text = parts[0].get("text")
    if not isinstance(text, str) or not text.strip():
        raise TaggerError("AI response did not include text.", status_code=502)
    return text


def default_gemini_call(image_bytes, mime_type, prompt, api_key=None, model=None, opener=urlopen):
    key = api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        raise TaggerError(
            "GEMINI_API_KEY is not set on the server. Enter details manually.",
            status_code=503,
        )

    chosen_model = (model or os.environ.get("GEMINI_MODEL", "")).strip() or DEFAULT_GEMINI_MODEL
    url = f"{GEMINI_API_BASE}/{chosen_model}:generateContent"
    encoded_image = base64.b64encode(image_bytes).decode("ascii")
    body = json.dumps(
        {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": mime_type,
                                "data": encoded_image,
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {"responseMimeType": "application/json"},
        }
    ).encode("utf-8")

    # Send key via header so it never appears in URLs or logs.
    request = Request(
        url,
        data=body,
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": key,
        },
        method="POST",
    )

    try:
        with opener(request, timeout=20) as response:
            raw = response.read().decode("utf-8")
    except HTTPError as error:
        if error.code == 429:
            raise TaggerError(
                "AI rate limit reached. Wait a moment or enter details manually.",
                status_code=429,
            ) from error
        raise TaggerError(
            f"AI service returned HTTP {error.code}. Enter details manually.",
            status_code=502,
        ) from error
    except (OSError, URLError) as error:
        raise TaggerError(
            "Could not reach the AI service. Enter details manually.",
            status_code=502,
        ) from error

    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        raise TaggerError("AI service returned invalid JSON.", status_code=502) from error

    return _extract_gemini_text(payload)


def _strip_code_fence(text):
    cleaned = text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines:
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


def parse_suggestion(raw_text):
    if not isinstance(raw_text, str) or not raw_text.strip():
        raise TaggerError("AI returned an empty response.", status_code=502)

    try:
        data = json.loads(_strip_code_fence(raw_text))
    except json.JSONDecodeError as error:
        raise TaggerError("AI response could not be read as JSON.", status_code=502) from error

    if not isinstance(data, dict):
        raise TaggerError("AI response must be a JSON object.", status_code=502)

    name = data.get("name")
    name = name.strip() if isinstance(name, str) else ""

    category = data.get("category")
    category = category.strip().lower() if isinstance(category, str) else ""
    if category not in CATEGORIES:
        category = ""

    color = data.get("color")
    color = color.strip().lower() if isinstance(color, str) else ""

    season = data.get("season")
    season = season.strip().lower() if isinstance(season, str) else ""

    raw_modes = data.get("modes")
    modes = []
    if isinstance(raw_modes, list):
        for item in raw_modes:
            if isinstance(item, str):
                cleaned = clean_mode(item)
                if cleaned and cleaned not in modes:
                    modes.append(cleaned)

    if not any([name, category, color, season, modes]):
        raise TaggerError("AI did not suggest any garment details.", status_code=502)

    return {
        "name": name,
        "category": category,
        "color": color,
        "season": season,
        "modes": modes,
    }


def scan_garment(image_bytes, mime_type, model_call=default_gemini_call):
    try:
        raw_text = model_call(image_bytes, mime_type, TAGGER_PROMPT)
    except TaggerError:
        raise
    except Exception as error:
        raise TaggerError(
            "Photo scan failed. Enter details manually.",
            status_code=502,
        ) from error
    return parse_suggestion(raw_text)
