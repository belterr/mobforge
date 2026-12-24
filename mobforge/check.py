"""The rules a model must pass, read from the .bbmodel alone. docs/commands.md lists them."""
import base64
import io
import json
from collections import Counter, defaultdict
from dataclasses import dataclass

import numpy as np
from PIL import Image

from .pose import FRAME, Rig, frames

ANGLES = (-45, -22.5, 0, 22.5, 45)
MAX_COLOURS = 16
SAME_PLANE = 0.03       # px between two faces that flicker
MIN_OVERLAP = 0.05      # px
PARALLEL = 0.999985     # cosine
OUTSIDE = 1             # px a blow may pass its area
FACE_SIDES = {"west": (0, 0), "east": (0, 1), "down": (1, 0), "up": (1, 1), "north": (2, 0), "south": (2, 1)}


@dataclass(frozen=True)
class Problem:
    rule: str
    text: str
    warning: bool = False


def check(data, areas=(), translucent=False):
    rig = Rig(data)
    problems = [*shapes(rig), *uvs(rig, data), *textures(data, translucent)]
    broken = list(expressions(data))
    if broken:
        return problems + broken
    problems += keyframes(data)
    hits = defaultdict(dict)
    problems += bad_areas(rig, data, areas)
    for animation in [None, *data["animations"]]:
        times = frames(animation) if animation else [0]
        matrices = rig.cube_matrices(animation, times)
        for time, pairs in zip(times, shared_planes(rig, matrices)):
            for pair in pairs:
                hits[pair].setdefault(animation["name"] if animation else "rest", []).append(time)
        problems += blows(rig, matrices, times, [a for a in areas if animation and a["animation"] == animation["name"]])
    return problems + [Problem("shared-plane", f"{a} and {b}: {spans(where)}") for (a, b), where in hits.items()]


def spans(where):
    return ", ".join(f"{name} {times[0]:g}-{times[-1]:g} s ({len(times)} poses)" for name, times in where.items())


def shapes(rig):
    for cube in rig.cubes:
        low, high = cube.data["from"], cube.data["to"]
        if any(v != int(v) for v in (*low, *high)):
            yield Problem("whole-pixel", f"{cube.name}: from {low} to {high}")
        sizes = np.subtract(high, low)
        if min(sizes) < 0:
            yield Problem("inside-out", f"{cube.name}: size {sizes.tolist()}")
        if sum(sizes == 0) > 1:
            yield Problem("no-area", f"{cube.name}: size {sizes.tolist()}")
        turned = [a for a in cube.data.get("rotation", ()) if a]
        if len(turned) > 1 or any(a not in ANGLES for a in turned):
            yield Problem("cube-angle", f"{cube.name}: rotation {cube.data['rotation']}")
    for bone in rig.bones:
        if np.count_nonzero(bone.rotation) > 1:
            yield Problem("one-axis", f"bone {bone.name}: rest rotation {bone.rotation.tolist()}")


def uvs(rig, data):
    width, height = data["resolution"]["width"], data["resolution"]["height"]
    for cube in rig.cubes:
        w, h, d = np.subtract(cube.data["to"], cube.data["from"])
        sizes = {"north": (w, h), "south": (w, h), "east": (d, h), "west": (d, h), "up": (w, d), "down": (w, d)}
        for side, face in cube.data["faces"].items():
            if face["texture"] is None:
                continue
            u0, v0, u1, v1 = face["uv"]
            size = (abs(u1 - u0), abs(v1 - v0))
            if face.get("rotation", 0) in (90, 270):
                size = size[::-1]
            if size != sizes[side]:
                yield Problem("texel-ratio", f"{cube.name}.{side}: UV {size[0]:g}x{size[1]:g}, face {sizes[side][0]:g}x{sizes[side][1]:g}")
            if min(u0, u1, v0, v1) < 0 or max(u0, u1) > width or max(v0, v1) > height:
                yield Problem("uv-outside", f"{cube.name}.{side}: UV {face['uv']} on a {width}x{height} sheet")


def textures(data, translucent):
    for texture in data["textures"]:
        name = texture["name"]
        image = Image.open(io.BytesIO(base64.b64decode(texture["source"].split(",", 1)[1]))).convert("RGBA")
        if image.width % 16 or image.height % 16:
            yield Problem("sheet-size", f"{name}: {image.width}x{image.height}, not a multiple of 16")
        pixels = np.asarray(image).reshape(-1, 4)
        half = np.count_nonzero((pixels[:, 3] > 0) & (pixels[:, 3] < 255))
        if half and not translucent:
            yield Problem("half-transparent", f"{name}: {half} pixels")
        colours = np.unique(pixels[pixels[:, 3] > 0][:, :3], axis=0)
        if len(colours) > MAX_COLOURS:
            yield Problem("colours", f"{name}: {len(colours)} colours, the limit is {MAX_COLOURS}")
        if len(colours) and not colours[0].any():
            yield Problem("pure-black", name)


def each_key(data):
    for animation in data["animations"]:
        for animator in animation["animators"].values():
            for key in animator.get("keyframes", ()):
                if key["channel"] in ("rotation", "position", "scale"):
                    yield animation, animator["name"], key


def expressions(data):
    for animation, bone, key in each_key(data):
        for axis, value in key["data_points"][0].items():
            try:
                float(value)
            except ValueError:
                yield Problem("expression", f"{animation['name']}: {bone} {key['channel']}.{axis} at {key['time']:g} s is {value!r}, so no pose was checked")


def keyframes(data):
    times, off_grid, merged = defaultdict(list), Counter(), Counter()
    for animation, bone, key in each_key(data):
        name, time = animation["name"], key["time"]
        times[name, bone, key["channel"]].append(time)
        off_grid[name] += abs(time - round(time / FRAME) * FRAME) > 1e-6
        if not -1e-6 <= time <= animation["length"] + 1e-6:
            yield Problem("key-outside", f"{name}: {bone} {key['channel']} at {time:g} s, the length is {animation['length']:g} s")
    for (name, bone, channel), track in times.items():
        for time, count in Counter(track).items():
            if count > 1:
                yield Problem("doubled-key", f"{name}: {bone} {channel} has {count} keys at {time:g} s")
        merged[name] += len(set(track)) - len({round(time / FRAME) for time in track})
    for name, count in off_grid.items():
        if count:
            yield Problem("off-grid", f"{name}: BetterModel moves {count} keys to the nearest 50 ms, and {merged[name]} land on another key", warning=True)


def quads(rig):
    """The drawn faces: names, cube index, whether it is a plane, and four corners in order round the outward normal."""
    names, owners, flats, corners = [], [], [], []
    for index, cube in enumerate(rig.cubes):
        if rig.bones[cube.bone].hitbox:
            continue
        ends = np.array([cube.data["from"], cube.data["to"]], float)
        thin = ends[0] == ends[1]
        for side, (axis, end) in FACE_SIDES.items():
            if cube.data["faces"][side]["texture"] is None or (thin.any() and not thin[axis]):
                continue
            u, v = (axis + 1) % 3, (axis + 2) % 3
            face = np.empty((4, 3))
            face[:, axis] = ends[end, axis]
            face[:, u] = ends[[0, 1, 1, 0], u]
            face[:, v] = ends[[0, 0, 1, 1], v]
            names.append(cube.name if thin.any() else f"{cube.name}.{side}")
            owners.append(index)
            flats.append(thin.any())
            corners.append(face if end else face[::-1])
            if thin.any():
                break       # a plane's two sides are one face here
    return names, np.array(owners, int), np.array(flats, bool), np.array(corners).reshape(-1, 4, 3)


def shared_planes(rig, matrices):
    """For every pose, the pairs of faces that lie in one plane, overlap and are both visible, so they flicker."""
    names, owners, flats, corners = quads(rig)
    for pose in matrices:
        world = np.einsum("fij,fpj->fpi", pose[owners, :3, :3], corners) + pose[owners, None, :3, 3]
        normals = np.cross(world[:, 1] - world[:, 0], world[:, 3] - world[:, 0])
        area = np.linalg.norm(normals, axis=1)
        visible = area > 1e-3
        normals /= np.where(visible, area, 1)[:, None]
        middles = world.mean(axis=1)
        i, j, facing = near_planes(normals, middles)
        # Two solid cubes back to back hide each other's face.
        keep = (facing > 0) | flats[i] | flats[j]
        keep &= (owners[i] != owners[j]) & visible[i] & visible[j]
        i, j = i[keep], j[keep]
        keep = overlap(world[i], world[j], normals[i]) > MIN_OVERLAP
        yield [tuple(sorted((names[a], names[b]))) for a, b in zip(i[keep], j[keep])]


def near_planes(normals, middles):
    """Pairs of parallel faces at the same distance from the origin, with 1 or -1 for faces that look the same or opposite ways.

    Each face is listed twice, once with its normal reversed, and sorted by distance, so only neighbours are compared."""
    count = len(normals)
    distance = np.einsum("fi,fi->f", normals, middles)
    both = np.concatenate([distance, -distance])
    order = np.argsort(both)
    slack = SAME_PLANE + np.sqrt(2 * (1 - PARALLEL)) * np.linalg.norm(middles, axis=1).max(initial=0)
    first = np.arange(2 * count)
    last = np.searchsorted(both[order], both[order] + slack, side="right")
    sizes = last - first - 1
    a = np.repeat(first, sizes)
    b = np.arange(len(a)) - np.repeat(np.cumsum(sizes) - sizes, sizes) + a + 1
    a, b = order[a], order[b]
    i, j = a % count, b % count
    # Every pair turns up twice, mirrored. Keep the copy whose lower face is not reversed.
    keep = (i != j) & (np.where(i < j, a, b) < count)
    a, b, i, j = a[keep], b[keep], i[keep], j[keep]
    facing = np.where((a < count) == (b < count), 1, -1)
    keep = np.einsum("pi,pi->p", normals[i], normals[j]) * facing > PARALLEL
    i, j, facing = i[keep], j[keep], facing[keep]
    between = middles[j] - middles[i]
    gap = np.maximum(np.abs(np.einsum("pi,pi->p", normals[i], between)), np.abs(np.einsum("pi,pi->p", normals[j], between)))
    keep = gap <= SAME_PLANE
    return i[keep], j[keep], facing[keep]


def overlap(a, b, normal):
    """How deep pairs of parallelograms in one plane overlap, by the separating axis test. Arrays (pair, corner, xyz)."""
    edges = np.stack([a[:, 1] - a[:, 0], a[:, 3] - a[:, 0], b[:, 1] - b[:, 0], b[:, 3] - b[:, 0]], axis=1)
    axes = np.cross(edges, normal[:, None])
    axes /= np.linalg.norm(axes, axis=2)[:, :, None]
    on_a, on_b = axes @ a.transpose(0, 2, 1), axes @ b.transpose(0, 2, 1)
    return (np.minimum(on_a.max(2), on_b.max(2)) - np.maximum(on_a.min(2), on_b.min(2))).min(1)


def bad_areas(rig, data, areas):
    """Areas that would test nothing: a wrong name, or a time with no pose."""
    animations = {a["name"]: a for a in data["animations"]}
    cubes = {c.name for c in rig.cubes}
    for area in areas:
        name, start, end = area["animation"], area["from"], area["to"]
        if name not in animations:
            yield Problem("bad-area", f"the model has no animation {name}")
        elif not any(start <= time <= end for time in frames(animations[name])):
            yield Problem("bad-area", f"{name}: no pose between {start:g} and {end:g} s")
        if area["cube"] not in cubes:
            yield Problem("bad-area", f"{name}: the model has no cube {area['cube']}")


def blows(rig, matrices, times, areas):
    """A weapon that leaves the marked area during its blow. The area is centred on the model, in front of it (north)."""
    for area in areas:
        index = next((i for i, c in enumerate(rig.cubes) if c.name == area["cube"]), None)
        if index is None:
            continue
        low, high = np.array(rig.cubes[index].data["from"], float), np.array(rig.cubes[index].data["to"], float)
        corners = np.array([np.where(mask, high, low) for mask in np.ndindex(2, 2, 2)])
        worst = (0, 0)
        for time, pose in zip(times, matrices[:, index]):
            if area["from"] <= time <= area["to"]:
                x, _, z = (corners @ pose[:3, :3].T + pose[:3, 3]).T
                worst = max(worst, (float(past_edge(area, x, z).max()), time))
        if worst[0] > OUTSIDE:
            yield Problem("blow-outside", f"{area['animation']}: {area['cube']} is {worst[0]:.1f} px outside its area at {worst[1]:g} s")


def past_edge(area, x, z):
    """Pixels past the outline of a circle, or of a cone if the area has an angle."""
    distance = np.hypot(x, z)
    past = distance - area["radius"]
    if "angle" not in area:
        return past
    beyond = np.radians(np.abs(np.degrees(np.arctan2(x, -z))) - area["angle"] / 2)
    return np.maximum(past, distance * np.sin(np.clip(beyond, 0, np.pi / 2)))


def check_file(path, areas=(), translucent=False):
    with open(path, encoding="utf-8") as file:
        return check(json.load(file), areas, translucent)
