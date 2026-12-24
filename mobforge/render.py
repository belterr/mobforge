"""Draws a posed model with the shading Minecraft gives entities. Only the front of each face is drawn, as in the game."""
import base64
import io
from dataclasses import dataclass

import numpy as np
from PIL import Image

SAMPLES = 2     # per output pixel and axis
NEAR = 1.0
# For each side, the corner its texture starts at, the way across and the way down, as seen from outside. 1 is the cube's far end.
SIDES = {
    "north": ((1, 1, 0), (-1, 0, 0), (0, -1, 0)),
    "south": ((0, 1, 1), (1, 0, 0), (0, -1, 0)),
    "east": ((1, 1, 1), (0, 0, -1), (0, -1, 0)),
    "west": ((0, 1, 0), (0, 0, 1), (0, -1, 0)),
    "up": ((0, 1, 0), (1, 0, 0), (0, 0, 1)),
    "down": ((0, 0, 1), (1, 0, 0), (0, 0, -1)),
}


@dataclass
class Faces:
    owners: np.ndarray
    frames: np.ndarray      # (face, 3, 3): the way across, the way down and the first corner
    uvs: np.ndarray         # in texture pixels
    sheets: np.ndarray      # each face's texture: its width and the index of its first pixel in texels
    texels: np.ndarray      # the pixels of every texture, one after another

    def of(self, cubes):
        """Only the faces of these cubes."""
        keep = np.flatnonzero(np.isin(self.owners, cubes))
        return Faces(self.owners[keep], self.frames[keep], self.uvs[keep], self.sheets[keep], self.texels)


@dataclass
class Camera:
    eye: np.ndarray
    axes: np.ndarray        # rows: right, down, forward
    zoom: float             # pixels per pixel of distance, at a depth of 1
    size: tuple


def load_faces(rig, data):
    sheets = [np.asarray(Image.open(io.BytesIO(base64.b64decode(t["source"].split(",", 1)[1]))).convert("RGBA")) for t in data["textures"]]
    starts = np.cumsum([0] + [s.shape[0] * s.shape[1] for s in sheets])
    owners, frames, uvs, used = [], [], [], []
    for index, cube in enumerate(rig.cubes):
        if rig.bones[cube.bone].hitbox:
            continue
        ends = np.array([cube.data["from"], cube.data["to"]], float)
        for side, (corner, across, down) in SIDES.items():
            face = cube.data["faces"][side]
            frame = np.array([across * (ends[1] - ends[0]), down * (ends[1] - ends[0]), ends[corner, range(3)]])
            if face["texture"] is None or not frame[0].any() or not frame[1].any():
                continue
            texture = data["textures"][face["texture"]]
            sheet = sheets[face["texture"]]
            width, height = (texture.get(f"uv_{k}") or data["resolution"][k] for k in ("width", "height"))
            scale = np.array([sheet.shape[1] / width, sheet.shape[0] / height] * 2)
            owners.append(index)
            frames.append(frame)
            uvs.append(face["uv"] * scale)
            used.append((sheet.shape[1], starts[face["texture"]]))
    return Faces(np.array(owners), np.array(frames), np.array(uvs), np.array(used), np.concatenate([s.reshape(-1, 4) for s in sheets]))


def corners(faces, pose):
    """Every corner of every face that has a size in this pose."""
    return seen(faces, pose)[1].reshape(-1, 3)


def seen(faces, pose):
    """The cube and the four corners of every face that has a size in this pose."""
    across, down, start = np.moveaxis(placed(faces, pose), 1, 0)
    points = np.stack([start, start + across, start + down, start + across + down], axis=1)
    drawn = np.linalg.norm(np.cross(across, down), axis=1) > 1e-3
    return faces.owners[drawn], points[drawn]


def placed(faces, pose):
    turn = pose[faces.owners]
    frames = np.einsum("fij,fkj->fki", turn[:, :3, :3], faces.frames)
    frames[:, 2] += turn[:, :3, 3]
    return frames


def fit(points, yaw, pitch, size, field=30, margin=1.06):
    """The nearest camera with this direction that sees every point. Yaw 0 looks at the front, which faces north."""
    yaw, pitch = np.radians([yaw, pitch])
    forward = np.array([np.sin(yaw) * np.cos(pitch), -np.sin(pitch), np.cos(yaw) * np.cos(pitch)])
    right = np.array([-np.cos(yaw), 0, np.sin(yaw)])
    axes = np.array([right, np.cross(forward, right), forward])
    x, y, z = axes @ points.T
    reach = np.tan(np.radians(field) / 2) * np.array(size) / max(size) / margin
    bounds = [((v - r * z).max(), (-v - r * z).max(), r) for v, r in zip((x, y), reach)]
    back = max((a + b) / 2 / r for a, b, r in bounds)
    eye = axes.T @ [*((a - b) / 2 for a, b, _ in bounds), -back]
    return Camera(eye, axes, max(size) / 2 / np.tan(np.radians(field) / 2), size)


def shade(normals):
    x, y, z = normals.T
    return 0.5 + (1 + y) / 4 - 0.15 * x * x + 0.05 * z * z


def draw(faces, pose, camera):
    """RGBA picture of one pose, with a transparent background."""
    width, height = (n * SAMPLES for n in camera.size)
    zoom = camera.zoom * SAMPLES
    frames = placed(faces, pose)
    normals = np.cross(frames[:, 1], frames[:, 0])
    area = np.linalg.norm(normals, axis=1)
    seen = np.flatnonzero((area > 1e-3) & (np.einsum("fi,fi->f", normals, camera.eye - frames[:, 2]) > 1e-6))
    light = shade(normals[seen] / area[seen, None])
    project = np.array([[zoom, 0, width / 2], [0, zoom, height / 2], [0, 0, 1]]) @ camera.axes
    frames = frames[seen]
    frames[:, 2] -= camera.eye
    # Column by column: across, down and first corner on the screen. The inverse takes a pixel to its place on the face.
    screen = np.einsum("ij,fkj->fik", project, frames)
    back = np.linalg.inv(screen)
    points = screen @ np.array([[0, 1, 0, 1], [0, 0, 1, 1], [1, 1, 1, 1]])

    nearness = np.zeros(height * width)
    texel = np.zeros(height * width, int)
    lit = np.zeros(height * width)
    glass = []
    for i, face in enumerate(seen):
        box = pixel_box(points[i], width, height)
        if box is None:
            continue
        where, near, found = sample(faces, face, back[i], box, width)
        alpha = faces.texels[found, 3]
        front = (near > nearness[where]) & (alpha == 255)
        nearness[where[front]], texel[where[front]], lit[where[front]] = near[front], found[front], light[i]
        part = (alpha > 0) & (alpha < 255)
        if part.any():
            glass.append((near[part].mean(), where[part], near[part], found[part], light[i]))
    colour = np.zeros((height * width, 4), np.uint8)
    solid = np.flatnonzero(nearness)
    colour[solid] = shaded(faces.texels[texel[solid]], lit[solid, None])
    for _, where, near, found, light in sorted(glass, key=lambda g: g[0]):
        front = near > nearness[where]
        blend(colour, where[front], shaded(faces.texels[found[front]], light))
    return Image.fromarray(colour.reshape(height, width, 4)).reduce(SAMPLES)


def pixel_box(points, width, height):
    x, y, depth = points
    if depth.max() < NEAR:
        return None
    if depth.min() < NEAR:
        return 0, width, 0, height
    x, y = x / depth, y / depth
    left, right = max(0, int(x.min())), min(width, int(x.max()) + 1)
    top, bottom = max(0, int(y.min())), min(height, int(y.max()) + 1)
    return (left, right, top, bottom) if left < right and top < bottom else None


def sample(faces, face, back, box, screen):
    """The pixels a face covers inside a box of the screen, how near each is (1 / depth) and the texel it shows."""
    left, right, top, bottom = box
    xs, ys = np.arange(left, right) + 0.5, np.arange(top, bottom)[:, None] + 0.5
    s, t, near = (row[0] * xs + (row[1] * ys + row[2]) for row in back)
    inside = np.flatnonzero((near < 1 / NEAR) & (s >= 0) & (s < near) & (t >= 0) & (t < near))
    s, t, near = s.ravel()[inside], t.ravel()[inside], near.ravel()[inside]
    u0, v0, u1, v1 = faces.uvs[face]
    width, start = faces.sheets[face]
    u = inner(u0 + (u1 - u0) * s / near, u0, u1)
    v = inner(v0 + (v1 - v0) * t / near, v0, v1)
    rows, columns = np.divmod(inside, right - left)
    return (rows + top) * screen + columns + left, near, start + v * width + u


def inner(texels, first, last):
    """Whole texels, with the ones that fall on the far edge of the face moved inside."""
    return np.minimum(texels.astype(int), int(np.ceil(max(first, last))) - 1)


def shaded(texels, light):
    out = texels.astype(float)
    out[:, :3] *= light
    return np.rint(out)


def blend(colour, where, texels):
    under = colour[where].astype(float)
    alpha, below = texels[:, 3:] / 255, under[:, 3:] / 255
    total = alpha + below * (1 - alpha)
    under[:, :3] = (texels[:, :3] * alpha + under[:, :3] * below * (1 - alpha)) / total
    under[:, 3:] = total * 255
    colour[where] = np.rint(under)
