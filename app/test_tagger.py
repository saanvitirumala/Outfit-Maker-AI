import io
import json
from urllib.error import HTTPError

import pytest

from tagger import TaggerError, default_gemini_call, parse_suggestion, scan_garment


def test_scan_garment_uses_fake_model_and_cleans_fields():
    seen = {}

    def fake_model(image_bytes, mime_type, prompt):
        seen["bytes"] = image_bytes
        seen["mime"] = mime_type
        seen["prompt"] = prompt
        return json.dumps(
            {
                "name": "  Navy wool coat ",
                "category": "JACKET",
                "color": " Navy ",
                "season": "Winter",
                "modes": ["Business", "Casual", "business", "  Date  Night "],
            }
        )

    suggestion = scan_garment(b"img", "image/jpeg", model_call=fake_model)

    assert seen["bytes"] == b"img"
    assert seen["mime"] == "image/jpeg"
    assert suggestion == {
        "name": "Navy wool coat",
        "category": "jacket",
        "color": "navy",
        "season": "winter",
        "modes": ["business", "casual", "date night"],
    }


def test_parse_suggestion_handles_code_fence_and_unknown_category():
    fenced = '```json\n{"name": "Mystery hat", "category": "hat", "color": "black", "season": "all", "modes": []}\n```'
    result = parse_suggestion(fenced)
    assert result["name"] == "Mystery hat"
    assert result["category"] == ""
    assert result["color"] == "black"


def test_scan_garment_raises_on_invalid_json():
    with pytest.raises(TaggerError, match="JSON"):
        scan_garment(b"img", "image/png", model_call=lambda *_: "not json at all")


def test_scan_garment_raises_on_empty_suggestion():
    with pytest.raises(TaggerError, match="did not suggest"):
        scan_garment(b"img", "image/png", model_call=lambda *_: "{}")


def test_default_gemini_call_missing_key_raises_503(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    with pytest.raises(TaggerError, match="GEMINI_API_KEY") as exc:
        default_gemini_call(b"img", "image/png", "describe")
    assert exc.value.status_code == 503


def test_default_gemini_call_sends_key_in_header_not_url():
    secret = "test-secret-never-leak"
    captured = {}

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(
                {"candidates": [{"content": {"parts": [{"text": '{"name": "Tee"}'}]}}]}
            ).encode("utf-8")

    def fake_opener(request, timeout=20):
        captured["url"] = request.full_url
        captured["headers"] = {k.lower(): v for k, v in request.header_items()}
        return FakeResponse()

    text = default_gemini_call(
        b"img",
        "image/png",
        "describe",
        api_key=secret,
        model="gemini-2.5-flash",
        opener=fake_opener,
    )

    assert text == '{"name": "Tee"}'
    assert secret not in captured["url"]
    assert captured["headers"]["x-goog-api-key"] == secret


def test_default_gemini_call_handles_rate_limit_without_leaking_key():
    secret = "super-secret-key"

    def rate_limited(_request, timeout=20):
        raise HTTPError(
            "https://example.com",
            429,
            "Too Many Requests",
            hdrs={},
            fp=io.BytesIO(b""),
        )

    with pytest.raises(TaggerError, match="rate limit") as exc:
        default_gemini_call(
            b"img",
            "image/png",
            "describe",
            api_key=secret,
            opener=rate_limited,
        )
    assert exc.value.status_code == 429
    assert secret not in str(exc.value)
