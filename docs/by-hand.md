# Write a mob by hand

[Back to the start](../README.md)

You do not need an assistant. You write the script, and Mob Forge builds, checks and draws the model.

Run every command from the root of the repository.

## 1. Start a script

```
mobforge new stone_guard --base humanoid
```

This writes `mobs/stone_guard.py`, a script of grey boxes with joints in the right places. It never replaces a file you have. Pick the base that has the body of your mob:

| `blank` | `humanoid` | `winged` | `warning` |
|---|---|---|---|
| ![The blank base](base-blank.png) | ![The humanoid base](base-humanoid.png) | ![The winged base](base-winged.png) | ![The warning base](base-warning.png) |
| one box. The default | arms and legs with elbows and knees | wings with wrists | a circle on the ground for an area attack |

## 2. Build it

```
python mobs/stone_guard.py
```

The script saves the model in `build/stone_guard/` and checks it. It ends with `check passed`, or stops and says what is wrong. Never edit the files in `build/`, because the script writes them again each time.

## 3. Look at it

```
mobforge preview build/stone_guard/stone_guard.bbmodel
```

You get the front, the corner, the side and the back in one picture. The script also saves `stone_guard-preview.bbmodel`, a copy with a grey figure the size of a player next to your mob.

## 4. Loop

Write down the two or three weakest things in the picture, fix them in the script, and go back to step 2. That is how [the frog](frog.md) got better.

## What a script looks like

This is a whole mob. Copy it to `mobs/mushling.py` and run it.

```python
"""mushling: a small mushroom."""
from mobforge.kit import Packed, keys
from mobforge.model import cyc

PAL = {'R': '#d8483a', 'r': '#b03030', 'd': '#7a2230',      # cap
       'S': '#f0e2c4', 's': '#d2bd98', 'c': '#a58a6c',      # stem
       'e': '#2a1a22'}                                      # eyes

m = Packed('mushling', PAL, 64, 64, box=True)
m.bone('root', (0, 0, 0))
m.cube('root', 'stem', (-3, 0, -3), (3, 8, 3),
       {'up': 'S', 'side': 's', 'down': 'c'})
m.bone('hi_head', (0, 7, 0), 'root')
m.cube('hi_head', 'cap', (-6, 7, -6), (6, 13, 6),
       {'up': 'R', 'side': 'r', 'down': 'c'})

# a face, drawn pixel by pixel. A dot keeps the colour below
m.mark('stem', 'north', ['......',
                         '.e..e.',
                         '.e..e.',
                         '......',
                         '..ee..',
                         '......',
                         '......',
                         'cccccc'])


def spots(x, y, z, face, now):
    if (x // 2 + y // 2 + z // 2) % 4 == 0: return 'S'
    if y == 7: return 'd'


m.at('cap', spots)

# the cap sways to one side and back in 2 seconds
SWAY = cyc(2.0, [(0, (0, 0, -4)), (0.5, (0, 0, 4))])
m.animation('idle', 2.0, {'hi_head': {'rotation': keys('rotation', SWAY)}})

m.bone('hitbox', (0, 0, 0))
m.cube('hitbox', 'hitbox', (-6, 0, -6), (6, 13, 6), {})

if __name__ == '__main__':
    m.write()
```

<img src="mushling.png" alt="The mushling: a red cap with pale spots on a stem with a face" width="280">

- x grows to the east, y up and z to the south. The mob looks north, which is -z, and stands on y = 0.
- Units are pixels, and a block is 16 px. A player is 32 px tall.
- A bone turns about its pivot. A bone named `hi_...` turns to where the mob looks.
- The cube of the bone `hitbox` is the box that players hit.

## Tools for bigger mobs

| Function | What it saves you |
|---|---|
| `m.mirror(bone)` | Copies a leg or a wing to the other side with the same pixels, so you build only one |
| `stand(...)` | Bends the hips, knees and ankles so the feet stay on the ground while you animate only the body. The legs must hang straight down at rest |
| `stride(...)` | The path of the feet in a walk or a run |
| `reach(...)` | The angles that bring a hand to a point |
| `scene(...)` | Several models in one file, to look at an attack or a change of form |

They are in `mobforge/kit.py`, each with a short explanation.

All the commands and the rules of the check are in [Commands and rules](commands.md).
