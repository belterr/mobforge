# Attacks and ground warnings

Use this file only for what the user ordered. An attack does not need an area, and an area is never added on your own.
The order decides what the attack is, its shape on the ground, its size, its drawing and its effects. This file says how to build it.

## Timing

An attack has four parts:

1. The stance says which attack comes. If there are several, each starts with a different outline.
2. The pause. The creature almost stops for 0.2 to 0.4 s, so the player can read it.
3. The blow is the fastest part, 0.1 to 0.3 s.
4. The recovery lasts about 1 s. It is the player's chance to strike back.

Put keys on the 50 ms grid. BetterModel moves the others, and the check warns about them.

## Ground warnings

Build one only when the user orders an area.

- The order says whether the warning stays where it appeared or follows the player. Ask if it does not.
- `mobforge.ground` shows the outline at full size at once and grows a fill from its centre. The blow lands on the frame in which the fill meets the outline. Change this if the order says otherwise.
- Nothing hits outside the outline.
- A warning is a model of its own, because it marks a place in the world and must not turn with the creature. Draw it as a plane with cut-out pixels.
- Draw what the order says. Do not reuse the drawing of another creature or of the example.
- Tell the check the time and the size of every area, in pixels. 3 blocks are 48 px. `angle` makes a cone that opens to the front. The check fails if the cube leaves the area:

```json
[{"animation": "attack", "cube": "arm_r", "from": 1.1, "to": 1.2, "radius": 48}]
```

Save it as `mobs/<name>.areas.json` for `mobforge check --areas`, and pass the parsed list to `m.write(areas)`.

## A round warning and a scene

`mobforge.ground` has the shared parts. This script is complete and the tests run it. It uses `m` from the test figure in `kit.md`, saved as `mobs/test_figure.py`. Its grey circle is not a design.

```python
"""The ground warning of the test figure's stomp, and a scene to look at it."""
from mobforge.ground import floor, layers, player, polar, timed
from mobforge.kit import Packed, scene
from test_figure import m

HIT, END, RADIUS = 1.1, 2.4, 48     # the blow at 1.1 s. END is later than HIT + 1

ring = Packed('test_figure_ring', {'x': '#9a9a9a', 'y': '#5f5f5f'}, 192, 64)


def edge(x, z):
    """A line at full size, x and z in pixels from the centre. polar gives the distance and the angle."""
    r, angle = polar(x, z)
    return 'x' if RADIUS - 2 < r <= RADIUS else '.'


def disc(key):
    return lambda x, z: key if polar(x, z)[0] <= RADIUS - 2 else '.'


layers(ring, RADIUS, edge, disc('y'), disc('x'))      # the last one shows for the blow
ring.animation('attack', END, timed(HIT, END), 'once')

if __name__ == '__main__':
    figure, mark = m.bbmodel(m.png()), ring.bbmodel(ring.png())     # before write(), which adds the grey figure
    ring.write()
    # each part: model, prefix of its bone names, (x, z), {its animation: (the scene's animation, delay)}, turn
    scene('test_figure_scene', [
        (figure, '', (0, 0), {'attack': ('attack', 0)}),
        (mark, 'ring_', (0, 0), {'attack': ('attack', 0)}),
        (player().bbmodel(player().png()), 'player_', (0, -64), {}, 180),
        (floor(), 'floor_', (0, 0), {}),
    ])
```

A part that has animations shows only while it plays one of them. A part without animations always shows.
Fit the camera to the parts you want, with their prefixes, or the floor decides the size. Do not run the check on a scene:

```
mobforge preview build/<name>_scene/<name>_scene.bbmodel --animations attack --focus root ring_root --view high
```

`rise` in `mobforge.ground` gives the track of something that bursts out of the ground. `layers(..., turns=(135,))` draws a quarter straight ahead instead of a circle.

## Weapons and arms

- Move the weapon on its own path. Let `kit.reach` bend both arms to follow it. The script prints how far a hand is from the grip.
- An arm of one cube has no elbow. Lower the body until the fist touches the ground, and use `kit.place` to measure it.
- Sample a fast blow every 50 ms and a slow part every 100 ms.
- Keep the face clear of the weapon and the arms in the stance and in the blow. Look at the `-frames.png` from the front.

## What the plugin does

The model does not choose targets, deal damage, follow health or move across the ground. Write what the plugin has to do and when, such as "carries the creature 104 px ahead between 1.5 and 1.85 s".
For each ordered attack write its name, the moment of the blow, its area if it has one and how a player avoids it.
