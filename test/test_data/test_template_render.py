"""Tests for ``{{var}}`` template substitution."""
from __future__ import annotations

import pytest

from je_api_testka.data.template_render import (
    placeholder_roots,
    render_template,
    render_value,
    resolve_text,
    resolve_variables,
)
from je_api_testka.data.variable_store import VariableStore
from je_api_testka.utils.exception.exceptions import APITesterException, APIUndefinedVariableException


def test_render_value_substitutes_known_var():
    store = VariableStore()
    store.set("name", "alice")
    assert render_value("hi {{name}}", store=store) == "hi alice"


def test_render_value_unknown_returns_empty():
    store = VariableStore()
    assert render_value("hi {{name}}", store=store) == "hi "


def test_render_value_strict_raises():
    store = VariableStore()
    with pytest.raises(APITesterException):
        render_value("hi {{missing}}", store=store, strict=True)


def test_render_template_walks_dicts_lists():
    store = VariableStore()
    store.set("token", "abc")
    payload = {
        "headers": {"Authorization": "Bearer {{token}}"},
        "items": ["a", "{{token}}", {"k": "{{token}}"}],
    }
    rendered = render_template(payload, store=store)
    assert rendered["headers"]["Authorization"] == "Bearer abc"
    assert rendered["items"][1] == "abc"
    assert rendered["items"][2]["k"] == "abc"


@pytest.fixture
def store():
    filled = VariableStore()
    for name, value in {"id": 7, "on": True, "none": None, "user": {"name": "Ann", "tags": ["a"]},
                        "base-url": "https://x.invalid", "a.b": "exact"}.items():
        filled.set(name, value)
    return filled


@pytest.mark.parametrize("template, value, text", [
    ("{{id}}", 7, "7"),
    (" {{ id }} ", 7, "7"),
    ("n-{{id}}", "n-7", "n-7"),
    ("{{on}}", True, "true"),
    ("{{user}}", {"name": "Ann", "tags": ["a"]}, {"name": "Ann", "tags": ["a"]}),
    ("{{user.name}}/{{user.tags[0]}}", "Ann/a", "Ann/a"),
    ("x={{user}}", 'x={"name": "Ann", "tags": ["a"]}', 'x={"name": "Ann", "tags": ["a"]}'),
    ("{{base-url}}/v1", "https://x.invalid/v1", "https://x.invalid/v1"),
    ("{{a.b}}", "exact", "exact"),
    ({"k": ["{{id}}", 1]}, {"k": [7, 1]}, {"k": ["7", 1]}),
    ("no placeholder", "no placeholder", "no placeholder"),
])
def test_resolving_keeps_types_and_text_does_not(store, template, value, text):
    assert resolve_variables(template, store) == value
    assert resolve_text(template, store) == text


def test_a_variable_without_a_value_can_only_stand_alone(store):
    assert resolve_variables({"k": "{{none}}"}, store) == {"k": None}
    for resolve, template in ((resolve_variables, "a{{none}}"), (resolve_text, "{{none}}")):
        with pytest.raises(APIUndefinedVariableException, match="has no value"):
            resolve(template, store)


@pytest.mark.parametrize("template", ["{{nope}}", "a{{nope}}", "{{user.age}}", "{{user.tags[4]}}", "{{id.x}}"])
@pytest.mark.parametrize("resolve", [resolve_variables, resolve_text])
def test_a_missing_variable_raises(store, template, resolve):
    with pytest.raises(APIUndefinedVariableException, match="is not defined"):
        resolve(template, store)


def test_render_template_reaches_into_a_variable(store):
    assert render_template("{{user.name}}", store=store) == "Ann"


def test_placeholder_roots():
    assert placeholder_roots([{"a": "{{x}}/{{y.z[0]}}"}, "{{w}}", 3]) == {"x", "y", "w"}
