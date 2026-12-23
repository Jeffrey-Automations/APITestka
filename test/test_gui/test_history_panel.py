"""Tests for the history panel model."""
from __future__ import annotations

from je_api_testka.gui.history_panel import HistoryEntry, HistoryPanelModel
from je_api_testka.gui.request_model import RequestAuth, RequestSpec


def test_push_and_latest():
    model = HistoryPanelModel()
    model.push(HistoryEntry(method="GET", url="https://x.invalid", status=200))
    assert model.latest().status == 200
    assert len(model.all()) == 1


def test_buffer_respects_limit():
    model = HistoryPanelModel(limit=2)
    for index in range(5):
        model.push(HistoryEntry(method="GET", url=f"https://x.invalid/{index}"))
    assert len(model.all()) == 2


def test_clear_empties_buffer():
    model = HistoryPanelModel()
    model.push(HistoryEntry(method="GET", url="https://x.invalid"))
    model.clear()
    assert model.all() == []
    assert model.latest() is None


def test_an_entry_keeps_the_whole_request_but_does_not_print_it():
    spec = RequestSpec("get", "https://x.invalid", auth=RequestAuth("bearer", "", "hunter2"))
    entry = HistoryEntry("get", "https://x.invalid", spec=spec)
    assert entry.spec is spec
    assert "hunter2" not in repr(entry)
