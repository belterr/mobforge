"""Reads a .bbmodel and works out where every cube is at any time of an animation, the way Blockbench does."""
from bisect import bisect_right
from dataclasses import dataclass

import numpy as np

FRAME = 0.05        # BetterModel rounds keyframes to 50 ms
SAME_TIME = 1 / 1200
REST = {"rotation": (0, 0, 0), "position": (0, 0, 0), "scale": (1, 1, 1)}
# Blockbench turns keyframes the other way from the rest pose on these axes.
KEY_SIGN = {"rotation": (-1, -1, 1), "position": (-1, 1, 1), "scale": (1, 1, 1)}


@dataclass
class Bone:
    uuid: str
    name: str
    parent: int | None
    origin: np.ndarray
    rotation: np.ndarray
    hitbox: bool


@dataclass
class Cube:
    name: str
    bone: int
    data: dict


def is_hitbox(name):
    """BetterModel never draws the cubes of these bones: hitboxes and seats."""
    return name == "hitbox" or name.startswith(("b_", "ob_", "p_", "sp_"))


def matrices(rotation, pivot, shift=(0, 0, 0), scale=(1, 1, 1)):
    """One (4, 4) matrix for each row. Turns about `pivot`: x first, then y, then z."""
    (cx, cy, cz), (sx, sy, sz) = np.cos(np.radians(rotation)).T, np.sin(np.radians(rotation)).T
    turn = np.array([
        [cz * cy, cz * sy * sx - sz * cx, cz * sy * cx + sz * sx],
        [sz * cy, sz * sy * sx + cz * cx, sz * sy * cx - cz * sx],
        [-sy, cy * sx, cy * cx],
    ]).transpose(2, 0, 1) * np.reshape(scale, (-1, 1, 3))
    out = np.zeros((len(rotation), 4, 4))
    out[:, :3, :3] = turn
    out[:, :3, 3] = pivot + shift - np.einsum("bij,bj->bi", turn, pivot)
    out[:, 3, 3] = 1
    return out


def key_value(key):
    point = key["data_points"][0]
    return np.array([float(point[axis]) for axis in "xyz"])


def catmull_rom(points, x):
    """THREE.SplineCurve.getPoint, which Blockbench uses between smooth keyframes."""
    last = len(points) - 1
    i = min(int(x), last)
    t = x - i
    p0, p1, p2, p3 = (points[min(max(j, 0), last)] for j in (i - 1, i, i + 1, i + 2))
    v0, v1 = (p2 - p0) / 2, (p3 - p1) / 2
    return (2 * p1 - 2 * p2 + v0 + v1) * t**3 + (-3 * p1 + 3 * p2 - 2 * v0 - v1) * t**2 + v0 * t + p1


class Track:
    def __init__(self, keys, loops):
        keys = sorted(keys, key=lambda k: k["time"])
        self.times = [k["time"] for k in keys]
        self.values = [key_value(k) for k in keys]
        self.easing = [k["interpolation"] for k in keys]
        self.loops = loops and len(keys) >= 3

    def at(self, time):
        after = bisect_right(self.times, time)
        before = after - 1
        if after < len(self.times) and self.times[after] - time < SAME_TIME:
            return self.values[after]
        if before < 0:
            return self.values[0]
        if after == len(self.times) or time - self.times[before] < SAME_TIME or self.easing[before] == "step":
            return self.values[before]
        k = (time - self.times[before]) / (self.times[after] - self.times[before])
        if "catmullrom" not in (self.easing[before], self.easing[after]):
            return self.values[before] + (self.values[after] - self.values[before]) * k
        points = self.values[max(before - 1, 0):after + 2]
        start = min(before, 1)
        if self.loops and before == 0:
            points, start = [self.values[-2], *points], 1
        if self.loops and after == len(self.values) - 1:
            points = [*points, self.values[1]]
        return catmull_rom(points, start + k)


class Rig:
    def __init__(self, data):
        self.bones, self.cubes = [], []
        elements = {e["uuid"]: e for e in data["elements"]}
        # Format 5.0 keeps the bones' data apart from the tree.
        groups = {g["uuid"]: g for g in data.get("groups", ())}

        def walk(node, parent):
            group = groups.get(node["uuid"], node)
            here = len(self.bones)
            hidden = is_hitbox(group["name"]) or (parent is not None and self.bones[parent].hitbox)
            self.bones.append(Bone(group["uuid"], group["name"], parent, np.array(group["origin"], float),
                                   np.array(group.get("rotation", (0, 0, 0)), float), hidden))
            for child in node["children"]:
                if isinstance(child, str):
                    self.cubes.append(Cube(elements[child]["name"], here, elements[child]))
                else:
                    walk(child, here)

        for group in data["outliner"]:
            walk(group, None)

    def cube_matrices(self, animation, times):
        """Array (time, cube, 4, 4). Pass no animation for the rest pose."""
        tracks = {}
        bones = {b.uuid: i for i, b in enumerate(self.bones)}
        for uuid, animator in (animation["animators"] if animation else {}).items():
            for channel in REST:
                keys = [k for k in animator.get("keyframes", ()) if k["channel"] == channel]
                if keys and uuid in bones:
                    tracks[bones[uuid], channel] = Track(keys, animation["loop"] == "loop")
        fixed = matrices(np.array([c.data.get("rotation", (0, 0, 0)) for c in self.cubes], float), np.array([c.data["origin"] for c in self.cubes], float))
        owner = [c.bone for c in self.cubes]
        return np.array([self._bone_matrices(tracks, time)[owner] @ fixed for time in times])

    def _bone_matrices(self, tracks, time):
        moved = {channel: np.tile(np.array(rest, float), (len(self.bones), 1)) for channel, rest in REST.items()}
        for (i, channel), track in tracks.items():
            moved[channel][i] = track.at(time) * KEY_SIGN[channel]
        out = matrices(np.array([b.rotation for b in self.bones]) + moved["rotation"], np.array([b.origin for b in self.bones]),
                       moved["position"], moved["scale"])
        for i, bone in enumerate(self.bones):
            if bone.parent is not None:
                out[i] = out[bone.parent] @ out[i]
        return out


def frames(animation):
    return [round(i * FRAME, 2) for i in range(round(animation["length"] / FRAME) + 1)]
