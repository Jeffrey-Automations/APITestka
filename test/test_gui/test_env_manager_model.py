"""Tests for the GUI environment-manager model."""
from __future__ import annotations

import json

import pytest

from je_api_testka.data.env_profile import load_env_profile
from je_api_testka.gui.env_manager_model import EnvManagerModel
from je_api_testka.utils.exception.exceptions import APITesterException


@pytest.fixture
def model(variables):
    created = EnvManagerModel()
    created.upsert("dev", {"base": "https://dev.invalid", "limit": 20})
    created.upsert("prod", {"base": "https://prod.invalid"})
    return created


def test_upsert_and_list(model):
    assert [env.name for env in model.list_envs()] == ["dev", "prod"]
    values = model.values("dev")
    values["base"] = "changed"
    assert model.values("dev")["base"] == "https://dev.invalid"
    assert model.values("unknown") == {}


def test_activating_replaces_the_variables_of_the_one_before(model, variables):
    model.activate("dev")
    assert (model.active, variables.get("base"), variables.get("limit")) == ("dev", "https://dev.invalid", 20)
    model.activate("prod")
    assert variables.snapshot() == {"base": "https://prod.invalid"}


def test_deactivating_keeps_what_a_test_changed(model, variables):
    variables.set("mine", 1)
    model.activate("dev")
    variables.set("limit", 5)
    model.deactivate()
    assert model.active == ""
    assert variables.snapshot() == {"mine": 1, "limit": 5}


def test_a_reference_is_read_only_when_activated(model, variables, monkeypatch, tmp_path):
    reference = {"$env": "APITESTKA_TEST_TOKEN"}
    model.upsert("secret", {"token": reference})
    model.activate("dev")
    monkeypatch.delenv("APITESTKA_TEST_TOKEN", raising=False)
    with pytest.raises(APITesterException, match="APITESTKA_TEST_TOKEN"):
        model.activate("secret")
    assert model.active == "dev"
    assert variables.get("base") == "https://dev.invalid"
    monkeypatch.setenv("APITESTKA_TEST_TOKEN", "from-outside")
    model.activate("secret")
    assert variables.get("token") == "from-outside"
    assert model.values("secret") == {"token": reference}
    assert "from-outside" not in model.export_profile("secret", str(tmp_path / "s.json")).read_text(encoding="utf-8")


def test_rename_keeps_place_and_activity(model):
    model.activate("dev")
    model.rename("dev", "local")
    assert [env.name for env in model.list_envs()] == ["local", "prod"]
    assert model.active == "local"
    with pytest.raises(ValueError):
        model.rename("local", "prod")


def test_remove_deactivates(model, variables):
    model.activate("dev")
    model.remove("dev")
    assert model.active == ""
    assert variables.snapshot() == {}
    assert [env.name for env in model.list_envs()] == ["prod"]


def test_export_and_import_roundtrip(model, tmp_path):
    target = tmp_path / "envs.json"
    model.export_to_file(str(target))
    loaded = EnvManagerModel()
    assert loaded.import_from_file(str(target)) == ["dev", "prod"]
    assert loaded.values("dev") == model.values("dev")


def test_a_profile_for_the_command_line_goes_both_ways(model, tmp_path, variables):
    target = model.export_profile("dev", str(tmp_path / "staging.json"))
    load_env_profile(str(target), variables)
    assert variables.get("limit") == 20
    loaded = EnvManagerModel()
    assert loaded.import_from_file(str(target)) == ["staging"]
    assert loaded.values("staging") == model.values("dev")


def test_a_profile_of_references_is_one_profile(tmp_path):
    target = tmp_path / "ci.json"
    target.write_text(json.dumps({"token": {"$env": "A"}, "key": {"$env": "B"}}), encoding="utf-8")
    assert EnvManagerModel().import_from_file(str(target)) == ["ci"]


def test_import_rejects_non_object(tmp_path):
    target = tmp_path / "bad.json"
    target.write_text(json.dumps([1, 2]), encoding="utf-8")
    with pytest.raises(TypeError):
        EnvManagerModel().import_from_file(str(target))
