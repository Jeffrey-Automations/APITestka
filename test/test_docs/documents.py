"""Reads the documentation: its files, their code blocks and their headings."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator, List

ROOT = Path(__file__).parents[2]
DOCS = ROOT / "docs" / "source"
READMES = (ROOT / "README.md", ROOT / "README" / "README_zh-TW.md", ROOT / "README" / "README_zh-CN.md")
_FENCE = re.compile(r"^(?P<indent> *)```(?P<language>\w*)\n(?P<body>.*?)^(?P=indent)```$", re.MULTILINE | re.DOTALL)
_DIRECTIVE = re.compile(r"^\.\. code-block:: (?P<language>\w+)\n\n(?P<body>(?:(?: {3}.*)?\n)+)", re.MULTILINE)


@dataclass(frozen=True)
class Block:
    """One code block of one document."""

    source: str
    language: str
    body: str

    def __str__(self) -> str:
        first = self.body.strip().split("\n", 1)[0]
        return f"{self.source}: {first[:60]}"


def page(language: str, name: str) -> Path:
    """The path of a page of the guide, in ``Eng`` or ``Zh``."""
    return DOCS / language / "doc" / name / f"{name}_doc.rst"


def page_names(language: str) -> List[str]:
    """The names of every page of the guide in one language."""
    return sorted(path.parent.name for path in (DOCS / language / "doc").glob("*/*_doc.rst"))


def all_documents() -> List[Path]:
    """The READMEs and every page of the documentation."""
    return [*READMES, *sorted(DOCS.rglob("*.rst"))]


def blocks_of(path: Path) -> List[Block]:
    """Every code block of a Markdown or reStructuredText file."""
    text = path.read_text(encoding="utf-8")
    source = path.relative_to(ROOT).as_posix()
    if path.suffix == ".md":
        return [Block(source, found["language"], found["body"]) for found in _FENCE.finditer(text)]
    return [Block(source, found["language"], re.sub(r"^ {3}", "", found["body"], flags=re.MULTILINE).strip("\n") + "\n")
            for found in _DIRECTIVE.finditer(text + "\n")]


def every_block(language: str) -> List[Block]:
    """Every block written in ``language`` in any document."""
    return [block for path in all_documents() for block in blocks_of(path) if block.language == language]


def command_lines(program: str) -> Iterator[tuple[Block, str]]:
    """Every call of ``program`` in a shell block, with continued lines joined and variables and comments removed."""
    for block in every_block("bash"):
        for line in block.body.replace("\\\n", " ").split("\n"):
            call = re.sub(r"\s+#.*$", "", line).strip()
            call = re.sub(r"^(?:[A-Z_]+=\S+ +)+", "", call)
            call = call.removeprefix("opentelemetry-instrument ")
            if call.startswith(f"{program} "):
                yield block, re.sub(r"\s*(?:>>|>|&)\s*\S*$", "", call)
