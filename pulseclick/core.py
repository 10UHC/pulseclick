"""Settings and click scheduling. No Windows or GUI code, so it is easy to test."""

from __future__ import annotations

import json
import random
import threading
import time
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Callable

MIN_INTERVAL_MS = 1
MAX_INTERVAL_MS = 24 * 60 * 60 * 1000
BUTTONS = ("left", "right", "middle")


@dataclass
class Settings:
    hours: int = 0
    minutes: int = 0
    seconds: int = 0
    milliseconds: int = 100
    jitter_ms: int = 0
    button: str = "left"
    double: bool = False
    repeat: int = 0  # 0 means "until stopped"
    fixed_position: bool = False
    x: int = 0
    y: int = 0
    hotkey: int = 0x75  # F6
    always_on_top: bool = False

    @property
    def interval_ms(self) -> int:
        total = (
            (self.hours * 3600 + self.minutes * 60 + self.seconds) * 1000
            + self.milliseconds
        )
        return min(max(total, MIN_INTERVAL_MS), MAX_INTERVAL_MS)

    @classmethod
    def load(cls, path: Path) -> "Settings":
        """Read settings, falling back to the default for anything invalid."""
        settings = cls()
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return settings
        if not isinstance(data, dict):
            return settings
        for field in fields(cls):
            default = getattr(settings, field.name)
            value = data.get(field.name, default)
            if type(value) is type(default):
                setattr(settings, field.name, value)
        if settings.button not in BUTTONS:
            settings.button = "left"
        return settings

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")


def next_delay(
    interval_ms: int, jitter_ms: int, rand: Callable[[float, float], float] = random.uniform
) -> float:
    """Seconds to wait before the next click."""
    offset = rand(-jitter_ms, jitter_ms) if jitter_ms > 0 else 0
    return max(interval_ms + offset, MIN_INTERVAL_MS) / 1000


class ClickEngine:
    """Runs clicks on a background thread until stopped or the repeat count is hit.

    `click` returns False when it deliberately skipped a click.
    """

    def __init__(self, click: Callable[[Settings], bool]) -> None:
        self._click = click
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.count = 0
        self.error: str | None = None

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self, settings: Settings) -> None:
        if self.running:
            return
        self._stop = threading.Event()
        self.count = 0
        self.error = None
        snapshot = Settings(**asdict(settings))
        self._thread = threading.Thread(
            target=self._run, args=(snapshot, self._stop), daemon=True
        )
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()

    def join(self, timeout: float | None = None) -> None:
        if self._thread:
            self._thread.join(timeout)

    def _run(self, settings: Settings, stop: threading.Event) -> None:
        deadline = time.perf_counter()
        try:
            while not stop.is_set():
                if self._click(settings):
                    self.count += 1
                    if settings.repeat and self.count >= settings.repeat:
                        break
                deadline += next_delay(settings.interval_ms, settings.jitter_ms)
                # Schedule against a deadline so timing does not drift, but never
                # burst to "catch up" after a stall.
                now = time.perf_counter()
                deadline = max(deadline, now)
                if stop.wait(deadline - now):
                    break
        except OSError as exc:
            self.error = str(exc)
