"""Tests for the multi-language wrapper."""
from __future__ import annotations

import re
from pathlib import Path
from string import Formatter

import pytest

import je_api_testka
from je_api_testka.cli.run_cli import REPORTS
from je_api_testka.connection.cassette_session import CASSETTE_MODES
from je_api_testka.gui.check_model import CHECK_OPERATORS
from je_api_testka.gui.language_wrapper.english import english_word_dict
from je_api_testka.gui.language_wrapper.japanese import japanese_word_dict
from je_api_testka.gui.language_wrapper.multi_language_wrapper import LanguageWrapper
from je_api_testka.gui.language_wrapper.simplified_chinese import simplified_chinese_word_dict
from je_api_testka.gui.language_wrapper.traditional_chinese import traditional_chinese_word_dict
from je_api_testka.gui.records_model import RECORD_FILTERS
from je_api_testka.gui.request_model import AUTH_KINDS, BACKENDS, BODY_MODES
from je_api_testka.integrations.load_density import TASK_MODES
from je_api_testka.utils.generate_report.latency_trends import STATUS_ANOMALY, STATUS_INSUFFICIENT, STATUS_OK

LANGUAGES = {"English": english_word_dict, "Japanese": japanese_word_dict,
             "Simplified_Chinese": simplified_chinese_word_dict, "Traditional_Chinese": traditional_chinese_word_dict}
GUI = Path(je_api_testka.__file__).parent / "gui"
# Keys put together at run time: tr(f"check_{name}") and _choice(BODY_MODES, "body").
_COMPOSED = re.compile(r'tr\(f"([a-z_]+_)\{')
_CHOICES = ("body_", "auth_")


def _code() -> str:
    files = [path for path in GUI.rglob("*.py") if path.parent.name != "language_wrapper"]
    return "\n".join(path.read_text(encoding="utf-8") for path in files)


def _placeholders(text: str) -> list:
    return sorted((name, spec) for _literal, name, spec, _conversion in Formatter().parse(text) if name is not None)


@pytest.mark.parametrize("language", LANGUAGES)
def test_every_language_has_the_same_keys(language):
    assert set(LANGUAGES[language]) == set(english_word_dict)
    assert all(text.strip() for text in LANGUAGES[language].values())


def test_every_key_the_code_names_exists():
    used = set(re.findall(r'\btr\("([a-z_0-9]+)"\)', _code()))
    assert used
    assert used - set(english_word_dict) == set()


def test_no_text_is_left_over():
    code = _code()
    composed = (*_COMPOSED.findall(code), *_CHOICES)
    named = set(re.findall(r'"([a-z][a-z_0-9]+)"', code))
    assert [key for key in english_word_dict if key not in named and not key.startswith(composed)] == []


@pytest.mark.parametrize(("prefix", "names"), [
    ("check_", [name[1:] for name in CHECK_OPERATORS]), ("body_", BODY_MODES), ("auth_", AUTH_KINDS),
    ("backend_", BACKENDS), ("cassette_", CASSETTE_MODES), ("mode_", TASK_MODES), ("report_", REPORTS),
    ("show_", RECORD_FILTERS), ("verdict_", (STATUS_OK, STATUS_ANOMALY, STATUS_INSUFFICIENT)),
])
def test_every_choice_has_a_text(prefix, names):
    """A new operator, report or mode needs its text in every language."""
    assert [name for name in names if prefix + name not in english_word_dict] == []


@pytest.mark.parametrize("language", LANGUAGES)
def test_placeholders_agree(language):
    formatted = [key for key in set(re.findall(r'tr\("([a-z_0-9]+)"\)\.format', _code()))]
    assert formatted
    for key in formatted:
        assert _placeholders(LANGUAGES[language][key]) == _placeholders(english_word_dict[key]), key


def test_default_language_is_english():
    wrapper = LanguageWrapper()
    assert wrapper.language == "English"
    assert wrapper.language_word_dict["application_name"] == "APITestka"


def test_reset_language_switches_dict():
    wrapper = LanguageWrapper()
    wrapper.reset_language("Japanese")
    assert wrapper.language == "Japanese"
    assert wrapper.language_word_dict is japanese_word_dict
    wrapper.reset_language("Simplified_Chinese")
    assert wrapper.language_word_dict is simplified_chinese_word_dict


def test_reset_language_ignores_unknown():
    wrapper = LanguageWrapper()
    wrapper.reset_language("Klingon")
    assert wrapper.language == "English"
