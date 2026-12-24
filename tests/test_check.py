"""Each test breaks a clean model in one way and expects check to name that rule and nothing else."""
import base64
import copy
import io
import unittest

import numpy as np
from PIL import Image

from mobforge.check import check
from mobforge.kit import Packed, keys
from mobforge.pose import Rig, Track

AREA = {"animation": "swing", "cube": "blade", "from": 0.5, "to": 0.5, "radius": 24}


def clean():
    m = Packed("dummy", {"a": "#c0b090", "b": "#5a4a3a"}, 128, 64, box=True)
    m.bone("root", (0, 0, 0))
    m.cube("root", "body", (-4, 0, -4), (4, 12, 4), {"all": "a"})
    m.bone("arm", (6, 12, 0), "root")
    m.cube("arm", "blade", (5, 12, -20), (7, 14, 0), {"all": "b"})
    m.bone("b_body", (0, 0, 0), "root")
    m.cube("b_body", "b_body", (-4, 0, -4), (4, 12, 4), {})
    m.animation("swing", 1.0, {"arm": {"rotation": keys("rotation", [(0, (0, 0, 0)), (0.5, (0, 40, 0)), (1, (0, 0, 0))])}}, "once")
    return m.bbmodel(m.png())


def cube(data, name):
    return next(e for e in data["elements"] if e["name"] == name)


def arm_keys(data):
    return next(iter(data["animations"][0]["animators"].values()))["keyframes"]


def repaint(data, change):
    image = Image.open(io.BytesIO(base64.b64decode(data["textures"][0]["source"].split(",")[1])))
    pixels = np.asarray(image).copy()
    change(pixels)
    out = io.BytesIO()
    Image.fromarray(pixels).save(out, "PNG")
    data["textures"][0]["source"] = "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def second_body(data, shift):
    """A copy of the body, moved, in the same bone."""
    twin = copy.deepcopy(cube(data, "body"))
    twin.update(name="twin", uuid="twin", **{end: [v + d for v, d in zip(twin[end], shift)] for end in ("from", "to")})
    data["elements"].append(twin)
    data["outliner"][0]["children"].append("twin")


class CheckTest(unittest.TestCase):
    def setUp(self):
        self.data = clean()

    def expect(self, *rules, **options):
        self.assertEqual({p.rule for p in check(self.data, **options)}, set(rules))

    def test_clean_model(self):
        self.expect(areas=[AREA])

    def test_part_of_a_pixel(self):
        body = cube(self.data, "body")
        body["from"][1], body["to"][1] = 0.5, 12.5
        self.expect("whole-pixel")

    def test_cube_with_a_negative_size(self):
        body = cube(self.data, "body")
        body["from"], body["to"] = body["to"], body["from"]
        self.assertIn("inside-out", {p.rule for p in check(self.data)})

    def test_cube_that_is_a_line(self):
        cube(self.data, "body")["to"] = [-4, 12, -4]
        self.assertIn("no-area", {p.rule for p in check(self.data)})

    def test_sheet_size(self):
        image = Image.new("RGBA", (120, 64), "#c0b090")
        out = io.BytesIO()
        image.save(out, "PNG")
        self.data["textures"][0]["source"] = "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()
        self.expect("sheet-size")

    def test_cube_angle(self):
        cube(self.data, "body")["rotation"] = [0, 30, 0]
        self.expect("cube-angle")

    def test_bone_turned_on_two_axes(self):
        self.data["outliner"][0]["rotation"] = [10, 10, 0]
        self.expect("one-axis")

    def test_stretched_texture(self):
        cube(self.data, "body")["faces"]["north"]["uv"][2] += 1
        self.expect("texel-ratio")

    def test_face_past_the_sheet(self):
        cube(self.data, "body")["faces"]["north"]["uv"] = [124, 0, 132, 12]
        self.expect("uv-outside")

    def test_too_many_colours(self):
        def change(pixels):
            pixels[0, :17] = [[10 + i, 90, 90, 255] for i in range(17)]
        repaint(self.data, change)
        self.expect("colours")

    def test_half_transparent_and_black(self):
        def change(pixels):
            pixels[0, 0] = (90, 90, 90, 128)
            pixels[0, 1] = (0, 0, 0, 255)
        repaint(self.data, change)
        self.expect("half-transparent", "pure-black")
        self.expect("pure-black", translucent=True)

    def test_expression_in_a_key(self):
        arm_keys(self.data)[1]["data_points"][0]["x"] = "math.sin(query.anim_time)"
        self.expect("expression")

    def test_doubled_key(self):
        arm_keys(self.data).append(copy.deepcopy(arm_keys(self.data)[1]))
        self.expect("doubled-key")

    def test_key_after_the_end(self):
        arm_keys(self.data)[2]["time"] = 1.5
        self.expect("key-outside")

    def test_key_off_the_grid_is_a_warning(self):
        arm_keys(self.data)[1]["time"] = 0.52
        problem, = check(self.data)
        self.assertEqual((problem.rule, problem.warning), ("off-grid", True))

    def test_overlapping_cubes_that_share_a_plane(self):
        second_body(self.data, (2, 2, 0))
        self.expect("shared-plane")

    def test_cubes_back_to_back(self):
        second_body(self.data, (0, 12, 0))
        self.assertEqual([p for p in check(self.data) if "body.up and twin.down" in p.text], [])

    def test_shared_plane_only_while_moving(self):
        # At rest the blade's side is 1 px out from the body. At 0.5 s the arm has moved 1 px and lines up with it.
        blade = cube(self.data, "blade")
        blade.update({"from": [3, 4, -20], "to": [5, 6, 0]})
        self.expect()
        for key, x in zip(arm_keys(self.data), (0, 1, 0)):
            key.update(channel="position", interpolation="linear", data_points=[{"x": str(x), "y": "0", "z": "0"}])
        problems = check(self.data)
        self.assertEqual([p.text for p in problems], ["blade.east and body.east: swing 0.5-0.5 s (1 poses)"])

    def test_blow_outside_its_area(self):
        self.expect("blow-outside", areas=[AREA | {"radius": 16}])
        self.expect("blow-outside", areas=[AREA | {"angle": 20}])

    def test_area_that_tests_nothing(self):
        self.expect("bad-area", areas=[AREA | {"cube": "spear"}])
        self.expect("bad-area", areas=[AREA | {"animation": "swnig"}])
        self.expect("bad-area", areas=[AREA | {"from": 3, "to": 4}])


class PoseTest(unittest.TestCase):
    def test_smooth_curve_goes_through_its_keys(self):
        points = [{"time": t, "interpolation": "catmullrom", "data_points": [{"x": x, "y": 0, "z": 0}]} for t, x in ((0, 0), (1, 10), (2, 10), (3, 0))]
        track = Track(points, loops=False)
        self.assertEqual([track.at(t)[0] for t in range(4)], [0, 10, 10, 0])
        self.assertAlmostEqual(track.at(1.5)[0], 11.25)

    def test_bones_kept_apart_from_the_tree(self):
        data = clean()
        rest = Rig(data).cube_matrices(None, [0])
        groups = []

        def split(node):
            groups.append({k: v for k, v in node.items() if k != "children"})
            return {"uuid": node["uuid"], "children": [c if isinstance(c, str) else split(c) for c in node["children"]]}

        data["outliner"] = [split(g) for g in data["outliner"]]
        data["groups"] = groups
        np.testing.assert_array_equal(Rig(data).cube_matrices(None, [0]), rest)


if __name__ == "__main__":
    unittest.main()
