import os
import runpy
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from io import StringIO
from unittest import mock

from mobforge.cli import BASES, main


def new(*args):
    with mock.patch("sys.argv", ["mobforge", "new", *args]), redirect_stdout(StringIO()), redirect_stderr(StringIO()):
        try:
            main()
        except SystemExit as stop:
            return stop.code


class NewTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.enterContext(chdir(folder.name))
        self.enterContext(mock.patch("mobforge.model.BUILD", "build"))

    def test_every_base_passes_the_check(self):
        for base in BASES:
            with self.subTest(base):
                self.assertEqual(new(f"my_{base}", "--base", base), 0)
                with redirect_stdout(StringIO()) as out:
                    runpy.run_path(f"mobs/my_{base}.py", run_name="__main__")
                self.assertRegex(out.getvalue(), r"animations\n  check passed\n$")
                self.assertTrue(os.path.exists(f"build/my_{base}/my_{base}.bbmodel"))

    def test_keeps_an_existing_script(self):
        new("imp")
        with open("mobs/imp.py", "w") as file:
            file.write("mine")
        self.assertEqual(new("imp"), "mobs/imp.py exists already")
        with open("mobs/imp.py") as file:
            self.assertEqual(file.read(), "mine")

    def test_refuses_a_name_that_is_no_model_name(self):
        for bad in ("Imp", "../imp", "1imp", "stone-guard"):
            with self.subTest(bad):
                self.assertEqual(new(bad), 2)
        self.assertFalse(os.path.exists("mobs"))


if __name__ == "__main__":
    unittest.main()
