"""The request history, kept apart from the Qt list that shows it."""
from __future__ import annotations

import threading
from collections import deque
from dataclasses import dataclass, field
from typing import Deque, List, Optional

from je_api_testka.gui.request_model import RequestSpec

DEFAULT_HISTORY_LIMIT: int = 100


@dataclass
class HistoryEntry:
    """One sent request; ``spec`` brings all of it back. It can hold credentials, so it stays in memory."""

    method: str
    url: str
    status: Optional[int] = None
    summary: str = ""
    spec: Optional[RequestSpec] = field(default=None, repr=False)


class HistoryPanelModel:
    """Thread-safe ring buffer of :class:`HistoryEntry`."""

    def __init__(self, limit: int = DEFAULT_HISTORY_LIMIT) -> None:
        self._lock = threading.RLock()
        self._buffer: Deque[HistoryEntry] = deque(maxlen=limit)

    def push(self, entry: HistoryEntry) -> None:
        """Add the newest entry; the oldest goes when the history is full."""
        with self._lock:
            self._buffer.append(entry)

    def all(self) -> List[HistoryEntry]:
        """Return the entries, oldest first."""
        with self._lock:
            return list(self._buffer)

    def clear(self) -> None:
        """Forget every entry."""
        with self._lock:
            self._buffer.clear()

    def latest(self) -> Optional[HistoryEntry]:
        """Return the newest entry, or ``None``."""
        with self._lock:
            return self._buffer[-1] if self._buffer else None
