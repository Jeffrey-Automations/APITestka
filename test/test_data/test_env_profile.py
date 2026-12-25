"""Tests for env profile loader."""
from __future__ import annotations

import json

import pytest

from je_api_testka.data.env_profile import is_env_reference, load_env_profile, resolve_profile_value
from je_api_testka.data.variable_store import VariableStore
from je_api_testka.utils.exception.exceptions import APITesterException


def test_load_env_profile_writes_into_store(tmp_path):
    store = VariableStore()
    target = tmp_path / "dev.json"
    target.write_text(json.dumps({"base_url": "https://x.invalid", "token": "t"}), encoding="utf-8")
    profile = load_env_profile(str(target), store=store)
    assert profile.name == "dev"
    assert store.get("base_url") == "https://x.invalid"
    assert store.get("token") == "t"


def test_load_env_profile_rejects_non_object(tmp_path):
    target = tmp_path / "bad.json"
    target.write_text(json.dumps([1, 2]), encoding="utf-8")
    with pytest.raises(TypeError):
        load_env_profile(str(target), store=VariableStore())


def test_a_value_from_the_environment_is_masked_in_the_result(tmp_path, monkeypatch):
    monkeypatch.setenv("APITESTKA_TEST_TOKEN", "hush-hush")
    target = tmp_path / "dev.json"
    target.write_text(json.dumps({"token": {"$env": "APITESTKA_TEST_TOKEN"}, "limits": {"n": 1}}), encoding="utf-8")
    store = VariableStore()
    profile = load_env_profile(str(target), store=store)
    assert store.snapshot() == {"token": "hush-hush", "limits": {"n": 1}}
    assert "hush-hush" not in repr(profile)


def test_an_unset_environment_variable_sets_nothing(tmp_path, monkeypatch):
    monkeypatch.delenv("APITESTKA_TEST_TOKEN", raising=False)
    target = tmp_path / "dev.json"
    target.write_text(json.dumps({"a": 1, "token": {"$env": "APITESTKA_TEST_TOKEN"}}), encoding="utf-8")
    store = VariableStore()
    with pytest.raises(APITesterException, match="APITESTKA_TEST_TOKEN"):
        load_env_profile(str(target), store=store)
    assert store.snapshot() == {}


def test_only_the_exact_form_is_a_reference(monkeypatch):
    assert is_env_reference({"$env": "NAME"})
    assert not any(is_env_reference(value) for value in ("$env", {"$env": "NAME", "more": 1}, {}, None))
    monkeypatch.setenv("APITESTKA_TEST_VALUE", "x")
    assert resolve_profile_value("token", {"$env": "APITESTKA_TEST_VALUE"}) == "x"
    assert resolve_profile_value("limit", 20) == 20
