"""Tests for the terminal summary printer."""
from __future__ import annotations

import pytest

from je_api_testka.cli.cli_main import main
from je_api_testka.cli.tui_summary import render_terminal_summary
from je_api_testka.utils.generate_report.json_report import generate_json_report
from je_api_testka.utils.test_record.test_record_class import test_record_instance


def test_summary_includes_counts():
    test_record_instance.clean_record()
    test_record_instance.test_record_list.append({"request_url": "https://x.invalid"})
    test_record_instance.error_record_list.append([{"test_url": "https://y.invalid"}, "boom"])
    output = render_terminal_summary()
    assert "OK    1" in output
    assert "FAIL  1" in output
    assert "boom" in output
    test_record_instance.clean_record()


def test_summary_command_reads_a_saved_report(tmp_path, capsys):
    test_record_instance.test_record_list.append({"request_url": "https://x.invalid", "status_code": 200})
    test_record_instance.add_failure([{"http_method": "get", "test_url": "https://y.invalid"}, "boom"])
    generate_json_report(str(tmp_path / "run"))
    test_record_instance.clean_record()

    assert main(["summary", str(tmp_path / "run")]) == 0
    output = capsys.readouterr().out
    assert "OK    1" in output
    assert "FAIL  1" in output
    assert "https://y.invalid: boom" in output


@pytest.mark.parametrize("content", [None, "[1]", "{"])
def test_summary_command_refuses_what_is_no_report(tmp_path, capsys, content):
    if content is not None:
        for part in ("success", "failure"):
            (tmp_path / f"run_{part}.json").write_text(content, encoding="utf-8")
    assert main(["summary", str(tmp_path / "run")]) == 2
    assert "apitestka summary:" in capsys.readouterr().err


def test_summary_command_without_a_name_shows_this_process(capsys):
    assert main(["summary"]) == 0
    assert "OK    0" in capsys.readouterr().out
