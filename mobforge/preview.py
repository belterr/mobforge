"""Pictures and GIFs of a .bbmodel from fixed cameras."""
import json
import os
from concurrent.futures import ProcessPoolExecutor
from functools import partial

import numpy as np
from PIL import Image, ImageDraw

from .pose import FRAME, Rig, frames
from .render import corners, draw, fit, load_faces, seen

VIEWS = {"front": (0, 5), "corner": (35, 15), "side": (90, 5), "back": (180, 5), "high": (35, 40)}      # yaw, pitch
SHEET = ("front", "corner", "side", "back")
BACKGROUND = (139, 151, 160)
STRIP = 8           # frames in the still picture of an animation
LAST_FRAME = 600    # ms, for animations that do not loop


class Preview:
    def __init__(self, path, focus=(), size=(480, 480)):
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
        self.rig = Rig(data)
        self.faces = load_faces(self.rig, data)
        self.animations = {a["name"]: a for a in data["animations"]}
        self.framed = self.faces.of(self.under(focus)) if focus else self.faces
        self.size = size
        self.name = os.path.splitext(os.path.basename(path))[0]
        self.suffix = "".join(f"-{name}" for name in focus)
        self.folder = os.path.join(os.path.dirname(path), "preview")
        os.makedirs(self.folder, exist_ok=True)

    def under(self, names):
        """The cubes of these bones and of the bones below them."""
        missing = set(names) - {b.name for b in self.rig.bones}
        if missing:
            raise SystemExit(f"the model has no bone {', '.join(sorted(missing))}")
        inside = []
        for bone in self.rig.bones:
            inside.append(bone.name in names or (bone.parent is not None and inside[bone.parent]))
        return [i for i, cube in enumerate(self.rig.cubes) if inside[cube.bone]]

    def camera(self, poses, view):
        points = np.concatenate([corners(self.framed, pose) for pose in poses])
        if not len(points):
            raise SystemExit("there is nothing to see: every cube in focus has a size of 0 here")
        return fit(points, *VIEWS[view], self.size)

    def views(self):
        pose = self.rig.cube_matrices(self.animations.get("idle"), [0])
        cameras = [self.camera(pose, view) for view in SHEET]
        same_distance(cameras, corners(self.framed, pose[0]))
        pictures = [draw(self.faces, pose[0], camera) for camera in cameras]
        return self.save(grid(pictures, 2), "views")

    def animate(self, names, view, moments=()):
        """A GIF and a still strip of each animation. The strip shows these moments, or some spread over the whole."""
        missing = set(names) - set(self.animations)
        if missing:
            raise SystemExit(f"the model has no animation {', '.join(sorted(missing))}")
        with ProcessPoolExecutor(max(1, os.cpu_count() // 2)) as pool:
            films = []
            for name in names:
                animation = self.animations[name]
                times = frames(animation)
                if animation["loop"] == "loop":
                    times.pop()     # the same pose as the first
                poses = self.rig.cube_matrices(animation, times)
                films.append((name, times, poses, pool.map(partial(draw, self.faces, camera=self.camera(poses, view)), poses, chunksize=4)))
            for name, times, poses, pictures in films:
                pictures = [flat(p) for p in pictures]
                spread = np.divide(moments, FRAME) if moments else np.linspace(0, len(times) - 1, STRIP)
                chosen = np.unique(np.clip(spread.round().astype(int), 0, len(times) - 1))
                strip = grid([label(pictures[i], f"{times[i]:g} s{self.lowest(poses[i])}") for i in chosen], 4)
                yield self.save(strip, f"{name}-{view}-frames")
                yield self.save_gif(pictures, strip, f"{name}-{view}", self.animations[name]["loop"] == "loop")

    def lowest(self, pose):
        owners, points = seen(self.framed, pose)
        if not len(points):
            return ""
        heights = points[..., 1].min(axis=1)
        return f", lowest {heights.min():z.1f} {self.rig.cubes[owners[heights.argmin()]].name}"

    def save(self, picture, name):
        path = os.path.join(self.folder, f"{self.name}-{name}{self.suffix}.png")
        picture.save(path)
        return path

    def save_gif(self, pictures, strip, name, loops):
        path = os.path.join(self.folder, f"{self.name}-{name}{self.suffix}.gif")
        palette = strip.quantize(255, dither=Image.Dither.NONE)
        first, *rest = [p.quantize(palette=palette, dither=Image.Dither.NONE) for p in pictures]
        durations = [round(FRAME * 1000)] * len(pictures)
        if not loops:
            durations[-1] = LAST_FRAME
        first.save(path, save_all=True, append_images=rest, duration=durations, loop=0)
        return path


def same_distance(cameras, points):
    """Moves every camera back to the distance of the farthest, so the views share one scale."""
    middle = (points.min(axis=0) + points.max(axis=0)) / 2
    distances = [camera.axes[2] @ (middle - camera.eye) for camera in cameras]
    for camera, distance in zip(cameras, distances):
        camera.eye -= camera.axes[2] * (max(distances) - distance)


def flat(picture):
    out = Image.new("RGB", picture.size, BACKGROUND)
    out.paste(picture, mask=picture)
    return out


def label(picture, text):
    out = picture.copy()
    ImageDraw.Draw(out).text((8, 6), text, fill="black", font_size=20)
    return out


def grid(pictures, columns):
    width, height = pictures[0].size
    out = Image.new(pictures[0].mode, (width * columns, height * -(-len(pictures) // columns)))
    for i, picture in enumerate(pictures):
        out.paste(picture, (i % columns * width, i // columns * height))
    return out
