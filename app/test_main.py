import pytest

from main import parse_search_filters


def test_plain_search_text_is_a_name_filter():
    assert parse_search_filters("denim") == {"name": "denim"}


def test_search_filters_support_multiple_fields():
    assert parse_search_filters(
        "name=Blue, category=top, color=blue, season=fall, mode=casual"
    ) == {
        "name": "Blue",
        "category": "top",
        "color": "blue",
        "season": "fall",
        "mode": "casual",
    }


def test_search_filters_reject_unknown_fields():
    with pytest.raises(ValueError, match="Unknown filter"):
        parse_search_filters("brand=Acme")