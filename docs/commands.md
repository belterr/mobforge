# Commands and rules

[Back to the start](../README.md)

Run every command from the root of the repository.

| Command | What it does |
|---|---|
| `mobforge new NAME` | Writes a starting script. `--base` picks `blank`, `humanoid`, `winged` or `warning` |
| `mobforge preview MODEL` | Draws the model from four sides |
| `mobforge preview MODEL --animations` | Makes a GIF and a still strip of every animation, or only of the ones you name |
| `mobforge check MODEL ...` | Checks one or more models, also models made by hand. It exits with 1 if one of them has an error |

## Options of preview

| Option | What it does |
|---|---|
| `--animations [NAME ...]` | Draws these animations, or all of them if you name none |
| `--view NAME` | The camera of the animations: `front`, `corner`, `side`, `back` or `high`. The default is `corner` |
| `--times S ...` | The moments in the still strip, in seconds. Without it there are 8, spread over the animation |
| `--focus BONE ...` | Fits the cameras to these bones, for example the head |
| `--size WxH` | The size of each picture. The default is 480x480 |

Each moment in a strip shows the height of the lowest point and the cube it belongs to. A line such as `lowest -1.7 foot_l` means that this foot is 1.7 px in the ground.

## What the check finds

It tests the model at rest and every 50 ms of every animation. An error looks like this:

```
error shared-plane: fore_r.east and hind_r.east: walk 0.5-0.6 s (2 poses)
```

| Rule | What fails |
|---|---|
| `shared-plane` | Two visible faces lie in one plane and overlap, so they flicker in the game |
| `whole-pixel`, `texel-ratio` | A cube is off the pixel grid, or its texture is stretched |
| `cube-angle`, `one-axis` | A cube or a bone is turned in a way the style does not allow |
| `inside-out`, `no-area` | A cube has a negative size, or is a line or a point |
| `colours`, `pure-black`, `half-transparent` | The sheet has more than 16 colours, black pixels or half-transparent ones. `--translucent` allows the last |
| `sheet-size`, `uv-outside` | The sheet is not a multiple of 16, or a face leaves it |
| `doubled-key`, `key-outside`, `expression` | A keyframe is doubled, falls outside its animation or holds a formula |
| `off-grid` | A warning, not an error. BetterModel moves this key to the nearest 50 ms |
| `blow-outside`, `bad-area` | A weapon leaves the area you marked for its attack. These need `--areas FILE` |

`shared-plane` compares whole faces. It also reports two cut-out planes that overlap only where both are transparent.

The areas file lists the area attacks of one mob:

```json
[{"animation": "slam", "cube": "fore_r", "from": 0.6, "to": 0.7, "radius": 48, "angle": 90}]
```

Times are in seconds and the radius is in pixels. Each area is centred on the model. `angle` makes it a cone that opens to the front.

## Blocks and items

Mob Forge was made for creatures, but it also models blocks and items.

- **A block** is a BetterModel model, like a creature. A plugin has to place it, play its animation while a player mines it, and drop the item.
- **An item** cannot be a `.bbmodel`. Its script also has to write the files for the resource pack: the item definition, the model and the texture. No command exports them.

The ruby ore, the ruby and the sword of the first page pass the check. They have not been tried in the game yet.

## Limits

- The check finds technical faults. It cannot tell you if a mob looks good.
- `preview` shows shape, texture and movement. Light, particles, sounds and the distance at which a mob is seen need a look in the game. It ignores meshes, inflated cubes and turned face textures.
- The check does not report parts that sink into the ground. The strips of `preview --animations` show that number.
- `preview` does not draw the east side or the bottom. For a block, that is two of its six sides.
- Very curved shapes, many legs and exact copies of a picture take more loops.

## Files

| Path | Contents |
|---|---|
| [The skill](../.claude/skills/mobforge) | The instructions for the assistant |
| `mobs/` | Your mobs, one script for each. `new` makes the folder |
| `build/` | Generated models and pictures. Git ignores them |
| `mobforge/model.py`, `kit.py`, `ground.py` | What the scripts use to build bones, cubes, textures and animations |
| `mobforge/check.py`, `pose.py` | The rules, and the position of every cube at any time |
| `mobforge/preview.py`, `render.py` | The cameras, the pictures and the GIFs |
| `mobforge/templates/` | The scripts that `new` starts from |
| `tools/compare_blockbench.py` | Compares the pictures with Blockbench |
| `docs/` | These pages and their pictures |
| `tests/` | The tests |

## Tests

```
python -m unittest
```
