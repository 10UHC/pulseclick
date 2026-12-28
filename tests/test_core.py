import tempfile
import unittest
from pathlib import Path

from pulseclick.core import ClickEngine, Settings, next_delay


class SettingsTests(unittest.TestCase):
    def test_interval_combines_units_and_clamps(self):
        self.assertEqual(Settings(hours=1, minutes=1, seconds=1, milliseconds=1).interval_ms,
                         3_661_001)
        self.assertEqual(Settings(milliseconds=0).interval_ms, 1)
        self.assertEqual(Settings(hours=100).interval_ms, 86_400_000)

    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "sub" / "settings.json"
            Settings(button="right", double=True, x=-5).save(path)
            self.assertEqual(Settings.load(path), Settings(button="right", double=True, x=-5))

    def test_bad_files_fall_back_to_defaults(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            for content in ("not json", "[1]", '{"button": "nose", "seconds": "3"}'):
                path.write_text(content, encoding="utf-8")
                self.assertEqual(Settings.load(path), Settings())


class EngineTests(unittest.TestCase):
    def test_jitter_never_goes_below_minimum(self):
        self.assertEqual(next_delay(5, 50, rand=lambda low, high: low), 0.001)
        self.assertEqual(next_delay(100, 0), 0.1)

    def test_stops_after_repeat_count_ignoring_skipped_clicks(self):
        results = iter([False, True, True, True])
        engine = ClickEngine(lambda _s: next(results))
        engine.start(Settings(milliseconds=1, repeat=3))
        engine.join(2)
        self.assertFalse(engine.running)
        self.assertEqual(engine.count, 3)

    def test_stop_interrupts_a_long_wait(self):
        engine = ClickEngine(lambda _s: True)
        engine.start(Settings(hours=1))
        engine.stop()
        engine.join(2)
        self.assertFalse(engine.running)

    def test_click_errors_are_reported(self):
        def fail(_settings):
            raise OSError("blocked")

        engine = ClickEngine(fail)
        engine.start(Settings())
        engine.join(2)
        self.assertEqual(engine.error, "blocked")


if __name__ == "__main__":
    unittest.main()
