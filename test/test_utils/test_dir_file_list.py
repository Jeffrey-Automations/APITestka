"""Which files of a folder run, and in which order."""
from __future__ import annotations

from je_api_testka.utils.file_process import get_dir_file_list
from je_api_testka.utils.file_process.get_dir_file_list import get_dir_files_as_list


def test_files_come_in_the_order_of_their_paths(tmp_path):
    for name in ("b.json", "a/2.json", "a/10.json", "a.json", "c/d/e.json", "notes.txt"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("[]", encoding="utf-8")
    files = [file[len(str(tmp_path)) + 1:].replace("\\", "/") for file in get_dir_files_as_list(str(tmp_path))]
    assert files == ["a/10.json", "a/2.json", "a.json", "b.json", "c/d/e.json"]


def test_the_order_of_the_file_system_does_not_matter(monkeypatch):
    monkeypatch.setattr(get_dir_file_list, "_get_dir_files_as_list", lambda *_args: ["/t/b.json", "/t/a.json"])
    assert get_dir_files_as_list("/t") == ["/t/a.json", "/t/b.json"]


def test_a_folder_without_files(tmp_path):
    assert get_dir_files_as_list(str(tmp_path)) == []
