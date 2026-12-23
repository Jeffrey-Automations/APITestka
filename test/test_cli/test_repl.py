"""Tests for the JSON REPL."""
from __future__ import annotations

import io
import json

from je_api_testka.cli.repl import repl_loop


def test_repl_executes_action():
    inp = io.StringIO('[["AT_fake_uuid"]]\nexit\n')
    out = io.StringIO()
    processed = repl_loop(input_stream=inp, output_stream=out, show_prompt=False)
    assert processed == 1
    rendered = out.getvalue()
    assert "AT_fake_uuid" in rendered or "execute" in rendered


def test_repl_invalid_json_does_not_crash():
    inp = io.StringIO("not json\nexit\n")
    out = io.StringIO()
    processed = repl_loop(input_stream=inp, output_stream=out, show_prompt=False)
    assert processed == 0
    assert "invalid JSON" in out.getvalue()


def test_repl_handles_eof():
    inp = io.StringIO('[["AT_fake_uuid"]]')
    out = io.StringIO()
    processed = repl_loop(input_stream=inp, output_stream=out, show_prompt=False)
    assert processed == 1


def test_repl_takes_one_action_a_line():
    """The action on its own used to be read as a list of three actions."""
    inp = io.StringIO('["AT_fake_word", {"length": 4}]\n{"api_testka": [["AT_fake_word", {"length": 5}]]}\n')
    out = io.StringIO()
    assert repl_loop(input_stream=inp, output_stream=out, show_prompt=False) == 2
    words = [next(iter(json.loads(line).values())) for line in out.getvalue().splitlines()]
    assert [len(word) for word in words] == [4, 5]
