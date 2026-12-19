"""Run the terminal tools in an isolated copy so tests never touch player data."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import unittest
from uuid import uuid4


class LegacySafetyTests(unittest.TestCase):
    def setUp(self):
        source = Path(__file__).resolve().parents[1]
        self.root = Path.cwd() / (".legacy-test-" + uuid4().hex)
        self.root.mkdir()
        self.addCleanup(self.remove_copy)
        for folder in ("game", "devtools"):
            for path in (source / folder).rglob("*.py"):
                target = self.root / path.relative_to(source)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(path, target)
        self.stats = self.root / "devtools/statistics"
        self.report = self.root / "devtools/reports/report.txt"
        self.outputs = [self.stats / "statistics.json", self.stats / "training_data.csv", self.report]

    def remove_copy(self):
        self.assertEqual(self.root.resolve().parent, Path.cwd().resolve())
        self.assertTrue(self.root.name.startswith(".legacy-test-"))
        shutil.rmtree(self.root)

    def launch(self, module, answers=""):
        return subprocess.run([sys.executable, "-B", "-m", module], cwd=self.root, input=answers,
                              text=True, capture_output=True, check=True, timeout=30).stdout

    def test_truncated_save_retained_and_new_save_readable(self):
        path = self.root / "save.json"
        path.write_bytes(b'{"wins":')
        self.assertIn("Invalid save", self.launch("game.main", "Test\nq\n"))
        self.assertEqual(next(self.root.glob("save.*.bak")).read_bytes(), b'{"wins":')
        self.assertIn("Save Found", self.launch("game.main", "Test\nq\n"))
        self.assertEqual(json.loads(path.read_bytes())["wins"], 0)

    def test_invalid_counts_and_failed_backup_leave_batch_untouched(self):
        for path in self.outputs:
            path.write_bytes(b"previous batch")
        for answer in ("", "abc\n", "0\n", "-1\n"):
            self.assertIn("positive", self.launch("devtools.autobot.autobot", answer))
        backups = self.root / "devtools/backups"
        self.assertFalse(backups.exists())
        backups.write_bytes(b"blocked")
        self.assertIn("Cannot safely", self.launch("devtools.autobot.autobot", "2\n"))
        for path in self.outputs:
            self.assertEqual(path.read_bytes(), b"previous batch")

    def test_prior_batch_and_luna_export_survive(self):
        for path in self.outputs:
            path.write_text(path.name)
        self.launch("devtools.autobot.autobot", "5\n")
        batch = next((self.root / "devtools/backups").iterdir())
        for path in self.outputs:
            self.assertEqual((batch / path.name).read_text(), path.name)
        self.assertEqual(len(json.loads(self.outputs[0].read_bytes())), 5)
        previous = self.stats / "training_data_simulations.csv"
        previous.write_bytes(b"old data")
        self.launch("devtools.statistics.csv_exporter_for_lunav3")
        self.assertEqual(next(self.stats.glob("*.bak")).read_bytes(), b"old data")
        self.assertEqual(len(previous.read_text().splitlines()), 6)
