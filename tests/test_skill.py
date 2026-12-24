"""Runs the scripts in the skill, so its instructions stay true."""
import os
import re
import runpy
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest import mock

SKILL = os.path.join(".claude", "skills", "mobforge")


def scripts(page):
    with open(os.path.join(SKILL, page), encoding="utf-8") as file:
        return re.findall(r"```python\n(.*?)```", file.read(), re.DOTALL)


class SkillTest(unittest.TestCase):
    def test_scripts(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch("mobforge.model.BUILD", folder), mock.patch("mobforge.kit.BUILD", folder), \
                mock.patch.object(sys, "path", [folder, *sys.path]):
            names = ("test_figure", "test_walker", "test_figure_ring")
            for name, script in zip(names, [*scripts("kit.md"), *scripts("attacks.md")], strict=True):
                path = os.path.join(folder, name + ".py")
                with open(path, "w", encoding="utf-8") as file:
                    file.write(script)
                with redirect_stdout(StringIO()) as out:
                    runpy.run_path(path, run_name="__main__")
                self.assertRegex(out.getvalue(), r"animations\n  check passed\n$")
            self.assertTrue(os.path.exists(os.path.join(folder, "test_figure_scene", "test_figure_scene.bbmodel")))


if __name__ == "__main__":
    unittest.main()
