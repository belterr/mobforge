"""Measures legs and mirrored parts with the pose code of the check, which is apart from the kit's own."""
import unittest

import numpy as np

from mobforge.check import check
from mobforge.kit import Packed, keys, stand, stride
from mobforge.pose import Rig, frames
from mobforge.render import corners, draw, fit, load_faces

LEGS = {f"{leg}_{s}": (f"{leg}_{s}", f"{leg}2_{s}", f"{leg}3_{s}", knee) for leg, knee in (("fore", "back"), ("hind", "front")) for s in "rl"}


def beast():
    """Four legs with a knee and an ankle, painted differently on every side."""
    m = Packed("beast", {"a": "#a0a0a0", "b": "#a04040", "c": "#40a040", "d": "#4040a0", "e": "#ffffff"}, 128, 64, box=True)
    m.bone("root", (0, 0, 0))
    m.bone("body", (0, 14, 0), "root")
    m.cube("body", "body", (-4, 12, -12), (4, 20, 12), {"all": "a"})
    for leg, z in (("fore", -7), ("hind", 8)):
        m.bone(f"{leg}_r", (7, 16, z), "body")
        m.cube(f"{leg}_r", f"{leg}_r", (5, 8, z - 2), (9, 18, z + 3), {"north": "b", "south": "c", "east": "d", "west": "b", "up": "c"})
        m.bone(f"{leg}2_r", (7, 9, z), f"{leg}_r")
        m.cube(f"{leg}2_r", f"{leg}2_r", (6, 2, z - 1), (8, 10, z + 2), {"all": "a"})
        m.bone(f"{leg}3_r", (7, 2, z), f"{leg}2_r")
        m.cube(f"{leg}3_r", f"{leg}3_r", (4, 0, z - 4), (10, 3, z + 4), {"all": "d", "north": "b", "up": "e"})
        m.at(f"{leg}_r", lambda x, y, z, face, now: "e" if y > 14 and (x > 7 or face == "east" and z % 3 == 0) else None)
        m.mirror(f"{leg}_r")
    return m


def feet(m, name):
    """Per time and foot: the corners of its cube."""
    data = m.bbmodel(m.png())
    rig = Rig(data)
    animation = next(a for a in data["animations"] if a["name"] == name)
    poses = rig.cube_matrices(animation, frames(animation))
    out = {}
    for i, cube in enumerate(rig.cubes):
        if cube.name[4:6] == "3_":
            ends = np.array([cube.data["from"], cube.data["to"]], float)
            points = np.array([[ends[i, 0], ends[j, 1], ends[k, 2]] for i, j, k in np.ndindex(2, 2, 2)])
            out[cube.name] = np.einsum("tij,pj->tpi", poses[:, i, :3, :3], points) + poses[:, i, None, :3, 3]
    return out


class StandTest(unittest.TestCase):
    def test_feet_stay_while_the_body_moves(self):
        m = beast()
        tracks = {"root": {"position": keys("position", [(0, (0, -0.5, 0)), (0.4, (1, -5, 2)), (1, (0, -0.5, 0))])},
                  "body": {"rotation": keys("rotation", [(0, (0, 0, 0)), (0.4, (-12, 6, 5)), (1, (0, 0, 0))])}}
        m.animation("crouch", 1, stand(m, 1, tracks, LEGS, loop="once"), "once")
        for name, points in feet(m, "crouch").items():
            with self.subTest(name):
                np.testing.assert_allclose(points, np.broadcast_to(points[:1], points.shape), atol=0.06)
                self.assertAlmostEqual(points[..., 1].min(), 0, delta=0.05)

    def test_stride(self):
        m = beast()
        path = stride(1, 10, 3, {"fore_r": 0, "hind_l": 0, "fore_l": 0.5, "hind_r": 0.5})
        tracks = {"root": {"position": keys("position", [(0, (0, -1.5, 0)), (1, (0, -1.5, 0))])}}
        m.animation("walk", 1, stand(m, 1, tracks, LEGS, path))
        points = feet(m, "walk")["fore3_r"]
        low = points[..., 1].min(axis=1)
        np.testing.assert_allclose(low[:12], 0, atol=0.05)
        self.assertAlmostEqual(low.max(), 3, delta=0.1)
        np.testing.assert_allclose(np.diff(points[:12, :, 2].mean(axis=1)), 10 / 12, atol=0.05)
        np.testing.assert_allclose(points[0], points[-1], atol=0.05)

    def test_knees_point_their_way(self):
        m = beast()
        tracks = {"root": {"position": keys("position", [(0, (0, -4, 0)), (1, (0, -4, 0))])}}
        m.animation("low", 1, stand(m, 1, tracks, LEGS))
        data = m.bbmodel(m.png())
        rig = Rig(data)
        poses = rig.cube_matrices(data["animations"][0], [0])[0]
        for name, z, way in (("fore2_r", -7, 1), ("hind2_l", 8, -1)):
            i = next(i for i, c in enumerate(rig.cubes) if c.name == name)
            knee = poses[i] @ (*rig.bones[rig.cubes[i].bone].origin, 1)
            self.assertGreater((knee[2] - z) * way, 3)

    def test_a_leg_that_is_too_short(self):
        m = beast()
        tracks = {"root": {"position": keys("position", [(0, (0, 0, 0)), (1, (0, 6, 0))], "linear")}}
        with self.assertRaisesRegex(SystemExit, "leg fore_r is 6.0 px too short for its foot at 1 s"):
            stand(m, 1, tracks, LEGS, loop="once")


class MirrorTest(unittest.TestCase):
    def test_both_sides_look_the_same(self):
        m = beast()
        data = m.bbmodel(m.png())
        rig = Rig(data)
        faces = load_faces(rig, data)
        pose = rig.cube_matrices(None, [0])[0]
        for a, b in ((0, 0), (35, -35), (90, -90), (140, -140)):
            one, two = (np.asarray(draw(faces, pose, fit(corners(faces, pose), yaw, 20, (200, 200)))).astype(int) for yaw in (a, b))
            different = (np.abs(one - two[:, ::-1]) > 40).any(axis=2).mean()
            self.assertLess(different, 0.02, f"from {a} and {b} degrees")

    def test_passes_the_check(self):
        m = beast()
        self.assertEqual([p.text for p in check(m.bbmodel(m.png()))], [])

    def test_a_turned_part(self):
        m = Packed("horns", {"a": "#a0a0a0"}, 64, 32, box=True)
        m.bone("root", (0, 0, 0))
        m.bone("horn_r", (3, 0, 0), "root", rotation=(0, 0, -30))
        m.cube("horn_r", "horn_r", (2, 0, -1), (4, 8, 1), {"all": "a"}, rotation=("y", 22.5))
        m.mirror("horn_r")
        rig = Rig(m.bbmodel(m.png()))
        right, left = rig.cube_matrices(None, [0])[0]
        for point in ((2, 0, -1), (4, 8, 1)):
            x, y, z, _ = right @ (*point, 1)
            np.testing.assert_allclose(left @ (-point[0], *point[1:], 1), (-x, y, z, 1), atol=1e-9)

    def test_a_name_without_a_side(self):
        m = beast()
        with self.assertRaisesRegex(SystemExit, "names that end in _r or _l, not body"):
            m.mirror("body")


if __name__ == "__main__":
    unittest.main()
