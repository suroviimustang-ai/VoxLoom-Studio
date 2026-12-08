import pytest

from voxloom import query_translation as translation


def test_english_queries_do_not_require_a_translator(monkeypatch):
    monkeypatch.setattr(translation, "available", lambda: False)
    queries = ["Speech", "Dog barking"]
    assert translation.translate_queries(queries) == queries


def test_missing_translator_is_actionable(monkeypatch):
    monkeypatch.setattr(translation, "available", lambda: False)
    with pytest.raises(RuntimeError, match="OPUS-MT"):
        translation.translate_queries(["речь"])


def test_reviewed_sound_terms_avoid_literal_translation_errors(monkeypatch):
    monkeypatch.setattr(translation, "available", lambda: True)
    source = ["хлопок двери", "лай собаки", "Шёпот", "Speech"]
    assert translation.translate_queries(source) == [
        "door slamming",
        "dog barking",
        "whispering",
        "Speech",
    ]
    assert source[0] == "хлопок двери"
