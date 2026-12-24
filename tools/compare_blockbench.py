"""Compares the drawing of a pose with Blockbench, from the same camera.

1. Open MODEL in Blockbench.
2. python tools/compare_blockbench.py MODEL ANIMATION TIME YAW PITCH
   writes build/compare/mine.png and prints a script.
3. Run the script in Blockbench and save the picture it returns as build/compare/blockbench.png.
4. python tools/compare_blockbench.py
   prints how much the pictures differ. Away from the edges the colours have to be the same.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

from mobforge.pose import Rig
from mobforge.render import corners, draw, fit, load_faces

FOLDER = os.path.join("build", "compare")
SIZE = 600
SCRIPT = """const eye = new THREE.Vector3(...%s), ahead = new THREE.Vector3(...%s);
Modes.options.animate.select(); Animation.all.find(a => a.name === %s).select(); Timeline.setTime(%s); Animator.preview();
const preview = Preview.selected, renderer = preview.renderer, canvas = renderer.domElement, ratio = renderer.getPixelRatio();
const hidden = []; scene.traverse(o => { if (o.visible && (o.isLine || o.isLineSegments || o.isSprite)) { o.visible = false; hidden.push(o); } });
three_grid.visible = false; const view = new THREE.Vector4(); renderer.getViewport(view);
const camera = new THREE.PerspectiveCamera(30, 1, 1, 5000); camera.position.copy(eye); camera.lookAt(eye.clone().add(ahead)); camera.updateMatrixWorld(true);
renderer.setViewport(0, 0, SIZE / ratio, SIZE / ratio); renderer.clear(); renderer.render(scene, camera);
const cut = document.createElement('canvas'); cut.width = cut.height = SIZE;
cut.getContext('2d').drawImage(canvas, 0, canvas.height - SIZE, SIZE, SIZE, 0, 0, SIZE, SIZE);
hidden.forEach(o => o.visible = true); three_grid.visible = true; renderer.setViewport(view); preview.render();
return cut.toDataURL('image/png');""".replace("SIZE", str(SIZE))


def prepare(path, name, time, yaw, pitch):
    with open(path, encoding="utf-8") as file:
        data = json.load(file)
    rig = Rig(data)
    faces = load_faces(rig, data)
    pose = rig.cube_matrices(next(a for a in data["animations"] if a["name"] == name), [float(time)])[0]
    camera = fit(corners(faces, pose), float(yaw), float(pitch), (SIZE, SIZE))
    os.makedirs(FOLDER, exist_ok=True)
    draw(faces, pose, camera).save(os.path.join(FOLDER, "mine.png"))
    print(SCRIPT % (camera.eye.tolist(), camera.axes[2].tolist(), json.dumps(name), time))


def compare():
    theirs = Image.open(os.path.join(FOLDER, "blockbench.png"))
    mine = Image.open(os.path.join(FOLDER, "mine.png"))
    a, b = (np.asarray(p.convert("RGBA")).astype(float) for p in (mine, theirs))
    outline = ((a[..., 3] > 127) != (b[..., 3] > 127)).mean()
    inside = (a[..., 3] == 255) & (b[..., 3] == 255) & even(a) & even(b)
    apart = np.abs(a - b)[inside].max(axis=1)
    print(f"outline: {outline:.2%} of the pixels differ")
    print(f"away from edges: {inside.sum()} pixels, {(apart > 1).mean():.2%} differ by more than 1 level of 255")


def even(picture):
    """Pixels with the colour of their neighbours."""
    steps = [np.abs(picture - np.roll(picture, 1, axis)).max(axis=2) for axis in (0, 1)]
    return np.maximum(*steps) < 3


if __name__ == "__main__":
    if len(sys.argv) == 1 and not os.path.exists(os.path.join(FOLDER, "blockbench.png")):
        raise SystemExit(__doc__)
    prepare(*sys.argv[1:]) if len(sys.argv) > 1 else compare()
