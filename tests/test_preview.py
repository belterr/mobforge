"""Draws one cube with a known texture and looks at the pixels."""
import json
import os
import tempfile
import unittest

import numpy as np
from PIL import Image

from mobforge.kit import Packed, keys
from mobforge.pose import Rig
from mobforge.preview import BACKGROUND, Preview
from mobforge.render import SIDES, corners, draw, fit, load_faces, shade

COLOURS = {"north": "#c03030", "south": "#30c030", "east": "#3030c0", "west": "#c0c030", "up": "#c030c0", "down": "#30c0c0"}
LOOKS = {"north": (0, 0), "south": (180, 0), "east": (-90, 0), "west": (90, 0), "up": (180, 90), "down": (180, -90)}
NORMALS = {side: np.cross(down, across) for side, (_, across, down) in SIDES.items()}


def dice(loop="once"):
    """Each side has its own colour and a white pixel in the corner its texture starts at."""
    palette = {side[0]: colour for side, colour in COLOURS.items()} | {"x": "#ffffff"}
    m = Packed("dice", palette, 64, 32, box=True)
    m.bone("root", (0, 0, 0))
    m.cube("root", "dice", (-4, 0, -4), (4, 8, 4), {side: side[0] for side in COLOURS})
    m.paint("dice", COLOURS, lambda x, y, w, h, front: "x" if x == y == 0 else None)
    m.animation("hop", 0.5, {"root": {"position": keys("position", [(0, (0, 0, 0)), (0.5, (0, 8, 0))], "linear")}}, loop)
    return m.bbmodel(m.png())


def picture(data, yaw, pitch, size=(64, 64)):
    rig = Rig(data)
    faces = load_faces(rig, data)
    pose = rig.cube_matrices(None, [0])[0]
    return np.asarray(draw(faces, pose, fit(corners(faces, pose), yaw, pitch, size))).astype(int)


class DrawTest(unittest.TestCase):
    def test_every_side_the_right_way_up(self):
        for side, look in LOOKS.items():
            with self.subTest(side):
                pixels = picture(dice(), *look)
                light = shade(np.array([NORMALS[side]], float))[0]
                rgb = np.array([int(COLOURS[side][i:i + 2], 16) for i in (1, 3, 5)])
                np.testing.assert_allclose(pixels[32, 32], [*rgb * light, 255], atol=1)
                rows, columns = np.nonzero((pixels[..., 3] == 255) & (pixels[..., :3].min(axis=2) > 120))
                self.assertGreater(len(rows), 0)
                self.assertLess(rows.max(), 20)
                self.assertLess(columns.max(), 20)

    def test_background_is_transparent_and_the_model_fits(self):
        pixels = picture(dice(), 35, 15, (96, 64))
        self.assertEqual(pixels[[0, 0, -1, -1], [0, -1, 0, -1], 3].tolist(), [0, 0, 0, 0])
        rows = np.flatnonzero(pixels[..., 3].any(axis=1))
        self.assertTrue(0 < rows[0] < 6 and 57 < rows[-1] < 63)


class PreviewTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = os.path.join(folder.name, "dice.bbmodel")

    def preview(self, data, **options):
        with open(self.path, "w", encoding="utf-8") as file:
            json.dump(data, file)
        return Preview(self.path, size=(48, 48), **options)

    def film(self, loop):
        _, path = self.preview(dice(loop)).animate(["hop"], "front")
        with Image.open(path) as film:
            times = []
            for i in range(film.n_frames):
                film.seek(i)
                times.append(film.info["duration"])
            return times

    def test_views_share_one_scale_away_from_the_origin(self):
        data = dice()
        cube = data["elements"][0]
        for end in ("from", "to"):
            cube[end][2] -= 200
        with Image.open(self.preview(data).views()) as sheet:
            drawn = np.asarray(sheet)[..., 3] > 0
        front, back = drawn[:48, :48], drawn[48:, 48:]
        self.assertAlmostEqual(front.any(axis=1).sum(), back.any(axis=1).sum(), delta=1)

    def test_animation_that_ends(self):
        self.assertEqual(self.film("once"), [50] * 10 + [600])

    def test_loop_does_not_repeat_its_first_pose(self):
        self.assertEqual(self.film("loop"), [50] * 10)

    def test_still_picture_of_chosen_moments(self):
        strip, _ = self.preview(dice()).animate(["hop"], "front", [0.2, 0.5])
        with Image.open(strip) as picture:
            self.assertEqual(picture.size, (4 * 48, 48))
            cells = [np.asarray(picture.crop((48 * i, 0, 48 * i + 48, 48))) for i in range(4)]
        self.assertFalse(np.array_equal(cells[0], cells[1]))
        self.assertFalse(cells[2].any())

    def test_names_the_lowest_part(self):
        m = Packed("pair", {"a": "#808080"}, 64, 32, box=True)
        m.bone("root", (0, 0, 0))
        m.cube("root", "high", (-4, 3, -4), (0, 8, 0), {"all": "a"})
        m.cube("root", "low", (1, -2, -4), (5, 8, 0), {"all": "a"})
        m.bone("hitbox", (0, 0, 0))
        m.cube("hitbox", "hitbox", (-4, -9, -4), (4, 8, 4), {})
        preview = self.preview(m.bbmodel(m.png()))
        self.assertEqual(preview.lowest(preview.rig.cube_matrices(None, [0])[0]), ", lowest -2.0 low")

    def test_camera_stays_still(self):
        _, path = self.preview(dice()).animate(["hop"], "front")
        with Image.open(path) as film:
            first = np.asarray(film.convert("RGB")).astype(int)
            film.seek(film.n_frames - 1)
            last = np.asarray(film.convert("RGB")).astype(int)
        drawn = [np.flatnonzero((np.abs(p - BACKGROUND) > 12).any(axis=(1, 2))) for p in (first, last)]
        self.assertGreater(drawn[0].min(), drawn[1].max() - 3)

    def test_unknown_names(self):
        with self.assertRaisesRegex(SystemExit, "no bone tail"):
            self.preview(dice(), focus=["tail"])
        with self.assertRaisesRegex(SystemExit, "no animation fly"):
            list(self.preview(dice()).animate(["fly"], "front"))

    def test_nothing_to_see(self):
        data = dice()
        data["animations"][0]["name"] = "idle"
        for key in next(iter(data["animations"][0]["animators"].values()))["keyframes"]:
            key.update(channel="scale", data_points=[{"x": "0", "y": "0", "z": "0"}])
        with self.assertRaisesRegex(SystemExit, "nothing to see"):
            self.preview(data).views()


if __name__ == "__main__":
    unittest.main()
