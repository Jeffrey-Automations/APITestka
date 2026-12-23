"""What the documentation says has to hold: commands, options, examples and the three languages."""
from __future__ import annotations

import ast
import importlib
import json
import re
import shlex
import tomllib

import pytest

from je_api_testka.cli.cli_main import build_parser
from je_api_testka.cli.completion import SUBCOMMANDS
from je_api_testka.utils.executor.action_executor import executor
from je_api_testka.validation import check_document

from .documents import DOCS, READMES, ROOT, all_documents, blocks_of, command_lines, every_block, page, page_names

LANGUAGES = ("Eng", "Zh")
SITE = "https://apitestka.readthedocs.io/en/latest/"
#: Problems of an example that shows only a part of a file.
LEFT_OUT = ("depends_on: no action has the id",)
VARIABLES = re.compile(r"APITESTKA_[A-Z_]+")
#: Constants of the package that look like environment variables.
NO_VARIABLES = {"APITESTKA_TOOLS"}

pytestmark = pytest.mark.skipif(not DOCS.is_dir(), reason="the documentation is not here")


def _commands() -> set:
    return {name for name in executor.event_dict if name.startswith("AT_")}


def _named_commands(path) -> set:
    return set(re.findall(r"\bAT_[a-z0-9_]+\b", path.read_text(encoding="utf-8")))


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_reference_lists_every_command(language):
    assert _named_commands(page(language, "commands")) == _commands()


@pytest.mark.parametrize("path", all_documents(), ids=lambda path: path.stem)
def test_no_document_names_a_command_that_does_not_exist(path):
    assert not {name for name in _named_commands(path) - _commands() if not name.endswith("_")}


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_command_line_page_lists_every_subcommand(language):
    text = page(language, "cli").read_text(encoding="utf-8")
    assert [name for name in SUBCOMMANDS if f"``apitestka {name}" not in text] == []


@pytest.mark.parametrize("subcommand", ["run", "validate"])
@pytest.mark.parametrize("language", LANGUAGES)
def test_the_command_line_page_names_every_option(language, subcommand):
    parser = build_parser()._subparsers._group_actions[0].choices[subcommand]
    options = {name for action in parser._actions for name in action.option_strings if name.startswith("--")}
    text = page(language, "cli").read_text(encoding="utf-8")
    assert [name for name in options - {"--help", "--output"} if name not in text] == []


@pytest.mark.parametrize("block, line", list(command_lines("apitestka")), ids=str)
def test_the_command_line_takes_every_example(block, line):
    arguments = shlex.split(line)[1:]
    if arguments == ["--help"] or arguments[-1] == "--help":
        return
    try:
        build_parser().parse_args(arguments)
    except SystemExit:
        pytest.fail(f"{block.source}: {line}")


def _actions_of(document) -> object:
    """The action list or file in a JSON example, or None when it is something else."""
    if isinstance(document, dict):
        return document if "api_testka" in document else None
    if isinstance(document, list) and document and isinstance(document[0], str):
        return [document]
    return document if isinstance(document, list) else None


@pytest.mark.parametrize("block", every_block("json"), ids=str)
def test_every_json_example_is_valid(block):
    actions = _actions_of(json.loads(block.body))
    if actions is None:
        return
    variables = re.findall(r"{{(\w+)}}", block.body)
    problems = [problem for problem in check_document(actions, variables) if problem.level == "error"]
    assert [problem for problem in problems if not problem.message.startswith(LEFT_OUT)
            and not re.search(r"cannot read \S+\.csv", problem.message)] == []


@pytest.mark.parametrize("block", every_block("python"), ids=str)
def test_every_python_example_imports_what_exists(block):
    for node in ast.walk(ast.parse(block.body)):
        if isinstance(node, ast.ImportFrom) and node.module.startswith("je_api_testka"):
            module = importlib.import_module(node.module)
            missing = [name.name for name in node.names if not hasattr(module, name.name)]
            assert missing == [], f"{block.source}: {node.module}"


def _code(path) -> list:
    """The code of a document without comments, which may be translated."""
    return [(block.language, re.sub(r"\s+#.*$", "", block.body, flags=re.MULTILINE).split("\n"))
            for block in blocks_of(path) if block.language != "text"]


def _structure(path) -> list:
    """The depth of every heading, and how many rows every table has."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".md":
        text = re.sub(r"^```.*?^```$", "", text, flags=re.MULTILINE | re.DOTALL)
        return [len(mark) for mark in re.findall(r"^(#+) ", text, re.MULTILINE)] + [text.count("\n|")]
    return [line[0] for line in re.findall(r"^(={3,}|-{3,}|~{3,})$", text, re.MULTILINE)] + [text.count("   * - ")]


def test_both_languages_have_the_same_pages():
    assert page_names("Eng") == page_names("Zh")


@pytest.mark.parametrize("name", page_names("Eng"))
def test_a_page_has_the_same_code_and_sections_in_both_languages(name):
    english, chinese = page("Eng", name), page("Zh", name)
    assert _code(chinese) == _code(english)
    assert _structure(chinese) == _structure(english)


@pytest.mark.parametrize("path", READMES[1:], ids=lambda path: path.stem)
def test_the_readmes_have_the_same_code_and_sections(path):
    assert _code(path) == _code(READMES[0])
    assert _structure(path) == _structure(READMES[0])


@pytest.mark.parametrize("path", READMES, ids=lambda path: path.stem)
def test_links_from_the_readmes_lead_somewhere(path):
    text = path.read_text(encoding="utf-8")
    for target in re.findall(re.escape(SITE) + r"([\w/]+)\.html", text):
        assert (DOCS / f"{target}.rst").is_file(), target
    for target in re.findall(r"\]\((?!https?:|#)([^)#]+)", text):
        assert (path.parent / target).exists(), target


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_page_is_in_the_index(language):
    index = (DOCS / language / f"{language}_index.rst").read_text(encoding="utf-8")
    assert sorted(re.findall(r"^ {3}doc/(\w+)/\1_doc$", index, re.MULTILINE)) == page_names(language)


def _extras() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["optional-dependencies"]


@pytest.mark.parametrize("path", [*READMES, page("Eng", "installation"), page("Zh", "installation")],
                         ids=lambda path: path.stem)
def test_every_extra_is_described(path):
    text = path.read_text(encoding="utf-8")
    extras = _extras()
    assert [name for name in extras if f"`{name}`" not in text] == []
    assert extras["gui"][0] in text


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_environment_variable_is_described(language):
    used = {name for path in (ROOT / "je_api_testka").rglob("*.py")
            for name in VARIABLES.findall(path.read_text(encoding="utf-8"))}
    text = page(language, "configuration").read_text(encoding="utf-8")
    assert [name for name in sorted(used - NO_VARIABLES) if name not in text] == []
