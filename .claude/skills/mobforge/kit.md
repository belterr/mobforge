# Writing a creature script

## Axes

- x grows to the east, y up, z to the south. The creature looks to the north, which is -z. Its right side is +x.
- Units are pixels. The feet stand on y = 0.
- Rest poses and `keys()` use the same angles. Positive x swings a hanging limb forward and leans a part that stands up, such as a body or a head, backwards. A body that bows needs a negative x. Positive y turns the front to the creature's left. Positive z lifts a hanging limb on its right side outwards.
- Blockbench stores keyframes with some signs reversed. `keys()` does that, so pass every track through it: `keys('rotation', points)`. Do not write reversed signs yourself.
- With box UV a cube takes `2 * (width + depth)` px of the sheet's width and `depth + height` of its height. A wide cube needs a wide sheet.
- Keyframes add to the rest pose. A scale of 1 is the normal size.

## Bone names

BetterModel reads these names:

| Name | Effect |
|---|---|
| `hi_...` | the bone and its children turn to where the creature looks. Use it for the head |
| `hitbox` | its cube is the box players hit |
| `b_...` | more hit boxes that follow their bones |

Name a bone `glow_...` if a plugin should draw it at full brightness, such as a ground warning. The name does nothing by itself, and `preview` draws the bone with normal light.
Hit boxes take an empty material, `{}`. The check, the preview and the game do not draw them.

## A test figure

This complete script shows the functions, and the tests run it. It is grey on purpose and is not a design to copy. A finished creature has every cube painted.

```python
"""Test figure: grey boxes with one motion of each kind, to show the functions."""
from mobforge.kit import Packed, keys
from mobforge.model import cyc

# grey: light (a), base (b), shade (c), deep (d), dark (e)
PAL = {'a': '#b4b4b4', 'b': '#929292', 'c': '#707070', 'd': '#4e4e4e', 'e': '#2c2c2c'}
GREY = {'up': 'a', 'north': 'b', 'east': 'b', 'west': 'b', 'south': 'c', 'down': 'd'}
SIDES = {'r': 1, 'l': -1}

m = Packed('test_figure', PAL, 64, 64, box=True)
m.bone('root', (0, 0, 0))
m.bone('body', (0, 6, 0), 'root')
m.cube('body', 'body', (-4, 5, -3), (4, 13, 3), GREY)
m.bone('hi_head', (0, 13, 0), 'body')
m.cube('hi_head', 'head', (-5, 12, -6), (5, 20, 4), GREY)
for s, k in SIDES.items():
    m.bone(f'arm_{s}', (k * 5, 12, 0), 'body')
    m.cube(f'arm_{s}', f'arm_{s}', *((4, 4, -1), (7, 12, 2)) if k > 0 else ((-7, 4, -1), (-4, 12, 2)), GREY)
    m.bone(f'leg_{s}', (k * 2, 6, 0), 'root')
    m.cube(f'leg_{s}', f'leg_{s}', *((1, 0, -2), (3, 6, 2)) if k > 0 else ((-3, 0, -2), (-1, 6, 2)), GREY)

# rows of keys: an arrow that points up on the front of the head
m.mark('head', 'north', ['..........',
                         '....ee....',
                         '...eeee...',
                         '..ee..ee..',
                         '..........',
                         '..........',
                         '..........',
                         '..........'])
# fn(x, y, z, face, key now) returns a key, '.' for a hole or None to keep the pixel: a grid that runs on from side to side
m.at('head', lambda x, y, z, face, now: 'd' if (x + z) % 4 == 0 or y % 4 == 0 else None, ('east', 'west', 'south'))

IDLE, WALK = 3.0, 0.8
m.animation('idle', IDLE, {
    'body': {'position': keys('position', cyc(IDLE, [(0, (0, 0, 0)), (0.5, (0, -0.4, 0))]))},
    'hi_head': {'rotation': keys('rotation', cyc(IDLE, [(0, (0, 0, 0)), (0.5, (4, 0, 0))]))},
})
STEP = [(0, (28, 0, 0)), (0.5, (-28, 0, 0))]
OTHER = [(0, (-28, 0, 0)), (0.5, (28, 0, 0))]
m.animation('walk', WALK, {
    'leg_r': {'rotation': keys('rotation', cyc(WALK, STEP))},
    'leg_l': {'rotation': keys('rotation', cyc(WALK, OTHER))},
    'arm_r': {'rotation': keys('rotation', cyc(WALK, OTHER))},
    'arm_l': {'rotation': keys('rotation', cyc(WALK, STEP))},
})
# a jump and a stomp that lands at 1.1 s. The landing key is linear, so the fall ends hard
m.animation('attack', 2.4, {
    'root': {'position': keys('position', [(0, (0, 0, 0)), (0.6, (0, 0, 0)), (0.9, (0, 9, 0)), (1.0, (0, 9, 0)), (1.1, (0, 0, 0), 'linear'), (2.4, (0, 0, 0))])},
    'body': {'rotation': keys('rotation', [(0, (0, 0, 0)), (0.6, (-14, 0, 0)), (0.9, (12, 0, 0)), (1.1, (-18, 0, 0)), (1.5, (-18, 0, 0)), (2.4, (0, 0, 0))])},
    'arm_r': {'rotation': keys('rotation', [(0, (0, 0, 0)), (0.9, (0, 0, 70)), (1.1, (0, 0, 20)), (2.4, (0, 0, 0))])},
    'arm_l': {'rotation': keys('rotation', [(0, (0, 0, 0)), (0.9, (0, 0, -70)), (1.1, (0, 0, -20)), (2.4, (0, 0, 0))])},
}, 'once')

m.bone('hitbox', (0, 0, 0))
m.cube('hitbox', 'hitbox', (-5, 0, -5), (5, 20, 5), {})

if __name__ == '__main__':
    m.write()
```

## Functions

| Function | Use |
|---|---|
| `m.bone(name, pivot, parent, rotation)` | a bone. The pivot is where it turns |
| `m.cube(bone, name, from, to, material)` | a cube. The material gives a colour per side: `up`, `down`, `north`, `south`, `east`, `west`, `side` for the four sides, `all` |
| `m.mark(cube, side, rows)` | draws rows of palette keys on a side, as seen from outside. `.` keeps the pixel |
| `m.paint(cube, sides, fn)` | paints by position on the side: `fn(x, y, w, h, front)` |
| `m.at(cube, fn, sides)` | paints by position in the model, so a pattern runs on from one cube to the next |
| `m.band(cube, sides, row, key)` | one row of a side. 0 is the top and -1 the bottom |
| `m.mirror(bone)` | copies a bone that ends in `_r`, with everything below it, to the `_l` side, or the other way round. Both sides share their pixels |
| `m.clone(bone, name, from, to, source, sides)` | a cube that reuses the pixels of another. `sides` says which side of the source each side takes: `{'north': 'north', 'south': 'north'}`. The others stay empty |
| `m.animation(name, length, tracks, loop)` | `loop` is `'loop'`, `'once'` or `'hold'` |
| `keys(channel, points, how)` | a track. `how` is `'catmullrom'` for smooth, `'linear'` or `'step'` |
| `cyc(length, points)` | a looping track from points at a part of the cycle between 0 and 1 |
| `lag(points, shift)` | the same points later, for parts that follow others |
| `ease(points, t)` | the value at a time, to sample a path |
| `place(m, pose, bone)` | `(turn, shift)` of a bone in a pose `{bone: (rotation, position)}`. The point p of that bone is then at `add(turn(t, p), shift)`. Use it to find the angle that puts a fist on the ground |
| `reach(shoulder, upper, lower, target, pole)` | the angles of an upper arm and an elbow that bring the hand to a point |
| `stand(m, length, tracks, legs, path, loop)` | adds the legs to the tracks of a body, with every foot where it belongs. See below |
| `stride(length, step, lift, phases)` | the path of the feet in a walk or a run, for `stand` |
| `scene(name, parts)` | several models in one file, to look at. See `attacks.md` |

`keys`, `ease`, `place`, `add`, `turn`, `reach`, `stand`, `stride` and `scene` are in `mobforge.kit`. `cyc` and `lag` are in `mobforge.model`.

The key `.` cuts a hole in `paint` and `at`. In `mark` it keeps the pixel, so cut holes with the other two.
`m.write()` saves the model in `build/<name>/`, adds a copy with a player figure and runs the check. It ends with `check passed` or stops with the errors.

## Legs that stay on the ground

When a body moves down or leans, legs with hand-made angles sink or float. Do not work those angles out yourself.
Write only the tracks of the body and pass them through `stand`. It bends the hips, the knees and the ankles so that every foot stays where you say.

```python
"""Test walker: grey boxes with four legs, to show mirror, stand and stride."""
from mobforge.kit import Packed, keys, stand, stride
from mobforge.model import cyc

m = Packed('test_walker', {'x': '#9a9a9a'}, 128, 64, box=True)
GREY = {'all': 'x'}
m.bone('root', (0, 0, 0))
m.bone('body', (0, 14, 0), 'root')
m.cube('body', 'body', (-4, 12, -14), (4, 20, 15), GREY)
# hip, knee and ankle in one vertical line. The three parts have different widths, so their sides never share a plane.
# The front and the hind feet do not meet in the walk. If they do, give them different places in x
for leg, z in (('fore', -9), ('hind', 10)):
    m.bone(f'{leg}_hip_r', (7, 16, z), 'body')
    m.cube(f'{leg}_hip_r', f'{leg}_hip_r', (5, 8, z - 2), (9, 18, z + 3), GREY)
    m.bone(f'{leg}_shin_r', (7, 9, z), f'{leg}_hip_r')
    m.cube(f'{leg}_shin_r', f'{leg}_shin_r', (6, 2, z - 1), (8, 10, z + 2), GREY)
    m.bone(f'{leg}_foot_r', (7, 2, z), f'{leg}_shin_r')
    m.cube(f'{leg}_foot_r', f'{leg}_foot_r', (4, 0, z - 4), (10, 3, z + 4), GREY)
    m.mirror(f'{leg}_hip_r')

# leg: upper bone, lower bone, foot, and where the knee points. A front leg of an animal bends to the back
LEGS = {f'{leg}_{s}': (f'{leg}_hip_{s}', f'{leg}_shin_{s}', f'{leg}_foot_{s}', knee)
        for leg, knee in (('fore', 'back'), ('hind', 'front')) for s in 'rl'}

# a crouch: the body goes down and bows, and the feet do not move
crouch = {'root': {'position': keys('position', [(0, (0, -0.5, 0)), (0.5, (0, -5, 1)), (1.2, (0, -0.5, 0))])},
          'body': {'rotation': keys('rotation', [(0, (0, 0, 0)), (0.5, (-8, 0, 0)), (1.2, (0, 0, 0))])}}
m.animation('crouch', 1.2, stand(m, 1.2, crouch, LEGS, loop='once'), 'once')

# a walk: 10 px a step, 3 px high, one foot after another
WALK = 1.0
body = {'root': {'position': keys('position', cyc(WALK, [(0, (0, -1.4, 0)), (0.25, (0, -1.8, 0)), (0.5, (0, -1.4, 0)), (0.75, (0, -1.8, 0))]))}}
path = stride(WALK, 10, 3, {'hind_l': 0, 'fore_l': 0.75, 'hind_r': 0.5, 'fore_r': 0.25})
m.animation('walk', WALK, stand(m, WALK, body, LEGS, path))

if __name__ == '__main__':
    m.write()
```

- `path(leg, t)` returns `(x, y, z, toes)`: how far the foot is from its place at rest in x and z, the height of its lowest point, and how many degrees the toes point down. Without a path every foot stays where it is. Write your own for a jump or a blow with a paw, with `ease` for its points.
- A leg has two halves that hang straight down at rest. The foot may be `None` if the lower half ends on the ground. A third joint, such as a hock, has to be part of the foot.
- Lower the body a little while it stands, because a straight leg cannot reach any farther. If a foot is out of reach, `stand` stops and says which leg, when and by how many pixels.
- `stand` ignores scale tracks.
- Say in the script how fast the plugin has to move the creature: `step / (0.6 * length)` px per second for `stride`. At another speed the feet slide.
