"""Tests for minisweagent.utils.text (lone-surrogate safety)."""

import json

import pytest

from minisweagent.utils.text import clean_surrogates, contains_surrogate, safe_write_text


def test_clean_lone_high_surrogate():
    assert clean_surrogates("a\ud83db") == "a\ufffdb"


def test_clean_lone_low_surrogate():
    assert clean_surrogates("a\udc00b") == "a\ufffdb"


def test_clean_valid_pair_joined():
    assert clean_surrogates("\ud83d\ude00") == "\U0001f600"


def test_clean_plain_text_unchanged():
    assert clean_surrogates("hello world") == "hello world"


def test_clean_non_string_unchanged():
    assert clean_surrogates(None) is None
    assert clean_surrogates(123) == 123


def test_contains_surrogate():
    assert contains_surrogate("a\ud83d")
    assert not contains_surrogate("plain")
    assert not contains_surrogate(None)


def test_clean_then_utf8_encode_never_raises():
    broken = "prefix \ud83d suffix \udc00 \ud83d\ude00"
    cleaned = clean_surrogates(broken)
    cleaned.encode("utf-8")  # must not raise
    assert "\ufffd" in cleaned
    assert "\U0001f600" in cleaned


def test_safe_write_text_replaces_surrogate(tmp_path):
    p = tmp_path / "traj.json"
    data = {"content": "broken \ud83d text"}
    safe_write_text(p, json.dumps(data, indent=2, ensure_ascii=False))
    text = p.read_text(encoding="utf-8")
    assert "\ufffd" in text
    assert "broken" in text
    assert json.loads(text)["content"] == "broken \ufffd text"
