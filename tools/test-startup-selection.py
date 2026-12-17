"""Offline regression fixtures. No target scripts are run."""
import hashlib
from pathlib import Path
import runpy
import tempfile
import unittest

audit = runpy.run_path(str(Path(__file__).with_name("check-startup-selection.py")))["audit"]


class StartupSelection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "S01fixture"
        self.path.write_bytes(b"fixture")
        self.pins = {self.path.name: hashlib.sha256(b"fixture").hexdigest()}
        self.data = dict(included_scripts=[dict(name=self.path.name)],
                         excluded_scripts=[], forbidden_steps=[],
                         unresolved_dependencies=[])

    def check(self):
        return audit(self.root, self.data, self.pins)

    def test_exact(self):
        self.assertEqual(self.check(), [])

    def test_new_entry(self):
        (self.root / "S97unknown").write_text("fixture")
        self.assertTrue(self.check())
        self.data["included_scripts"].append(dict(name="S97unknown"))
        self.assertTrue(self.check())

    def test_marker(self):
        self.data["forbidden_steps"].append(dict(script=self.path.name))
        self.assertTrue(self.check())

    def test_changed(self):
        self.path.write_text("changed")
        self.assertTrue(self.check())

    def test_link(self):
        self.path.rename(self.root / "target")
        self.path.symlink_to("target")
        self.assertTrue(self.check())

    def test_missing(self):
        self.path.unlink()
        self.assertTrue(self.check())

    def test_conflict(self):
        self.data["excluded_scripts"].extend(self.data["included_scripts"])
        self.assertTrue(self.check())

    def test_unknown_helper(self):
        self.data["unresolved_dependencies"].append("helper")
        self.assertTrue(self.check())

    def test_invalid_flags(self):
        for invalid in ("", {}, [{"script": None}]):
            self.data["forbidden_steps"] = invalid
            with self.assertRaises(ValueError):
                self.check()

    def test_no_review(self):
        self.pins.clear()
        with self.assertRaises(ValueError):
            self.check()


if __name__ == "__main__":
    unittest.main()
