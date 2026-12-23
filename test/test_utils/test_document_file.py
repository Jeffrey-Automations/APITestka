"""OpenAPI documents are read from JSON and YAML files."""
from __future__ import annotations

import builtins
import json

import pytest

from je_api_testka.contract.commands import read_openapi
from je_api_testka.utils.exception.exceptions import APIContractException
from je_api_testka.utils.file_process.document_file import read_document

YAML = """
openapi: 3.0.0
info: {version: 2026-01-02, title: Größe}
paths:
  /items:
    get:
      responses:
        200: {description: ok}
"""


@pytest.fixture
def yaml_file(tmp_path):
    path = tmp_path / "api.yaml"
    path.write_text(YAML, encoding="utf-8")
    return str(path)


def test_yaml_reads_like_the_same_json(yaml_file, tmp_path):
    pytest.importorskip("yaml")
    document = read_document(yaml_file)
    assert document["info"] == {"version": "2026-01-02", "title": "Größe"}
    assert document["paths"]["/items"]["get"]["responses"] == {"200": {"description": "ok"}}
    same = tmp_path / "api.json"
    same.write_text(json.dumps(document), encoding="utf-8")
    assert read_openapi(str(same)) == read_openapi(yaml_file) == document


@pytest.mark.parametrize("content", ["a: [", "!!python/object/apply:os.getcwd []", "&a [*a]"])
def test_bad_yaml(tmp_path, content):
    pytest.importorskip("yaml")
    path = tmp_path / "bad.yml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError):
        read_document(str(path))
    with pytest.raises(APIContractException):
        read_openapi(str(path))


def test_pyyaml_missing(yaml_file, monkeypatch):
    real_import = builtins.__import__

    def _without_yaml(name, *args, **kwargs):
        if name == "yaml":
            raise ImportError("simulated missing dep")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", _without_yaml)
    with pytest.raises(APIContractException, match="je_api_testka\\[yaml\\]"):
        read_openapi(yaml_file)
