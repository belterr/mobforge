"""Ground warnings: flat models that show where a blow will land, and a floor and a player to look at them with.

The outline appears at full size, a fill grows from the origin and meets it on the frame of the blow. Each layer is a plane
with cut-out pixels, in tiles of at most 48 px. A round one is a quarter turned four times, so the four share one drawing.
"""
import math

from .kit import Packed, keys

NONE, FULL = (0, 0, 0), (1, 1, 1)
EDGE, FILL, FLASH = 1, 2, 3         # the heights of the three layers, a pixel apart so they never flicker
ROUND = (0, 90, 180, -90)


def tiles(m, bone, name, height, radius, paint, turns):
    """A quarter circle in tiles, painted with paint(x, z) for x, z from 0, and the same drawing for every turn."""
    cuts = list(range(0, radius, 48)) + [radius]
    for n, yaw in enumerate(turns):
        b = m.bone(f'{bone}_{n}', (0, height, 0), bone, rotation=(0, yaw, 0))
        for i, (x0, x1) in enumerate(zip(cuts, cuts[1:])):
            for j, (z0, z1) in enumerate(zip(cuts, cuts[1:])):
                if math.hypot(x0, z0) >= radius: continue
                own = f'{name}_{i}{j}'
                if n == 0:
                    m.cube(b, own, (x0, height, z0), (x1, height, z1), {'up': next(iter(m.palette))})
                    m.at(own, lambda x, y, z, face, now: paint(x, z), ('up',))
                else: m.clone(b, f'{own}_{n}', (x0, height, z0), (x1, height, z1), own, {'up': 'up'})


def polar(x, z): return math.hypot(x + 0.5, z + 0.5), math.degrees(math.atan2(z + 0.5, x + 0.5))
def near(a, step): return abs((a + step / 2) % step - step / 2)      # degrees to the nearest multiple of step


def layers(m, radius, edge, fill, flash, turns=ROUND):
    """The three layers of a warning, each painted with fn(x, z) for a quarter from x, z = 0. Their bones are glow_edge, glow_fill
    and glow_flash. turns: (135,) for a quarter straight ahead."""
    m.bone('root', (0, 0, 0))
    for name, height, paint in (('edge', EDGE, edge), ('fill', FILL, fill), ('flash', FLASH, flash)):
        m.bone(f'glow_{name}', (0, height, 0), 'root'); tiles(m, f'glow_{name}', name, height, radius, paint, turns)


def timed(hit, end, born=0.0):
    """The tracks of a warning: the outline, the fill that grows from `born` to `hit`, and the blow, which fades by hit + 1."""
    flat = lambda k: (k, 1, k)
    grow = [(born, NONE, 'linear'), (born + 0.05, flat(0.05), 'linear'), (hit, FULL, 'linear')]
    return {'glow_edge': {'scale': keys('scale', [(0, FULL, 'linear'), (hit + 0.1, FULL, 'linear'), (hit + 0.15, NONE, 'linear'), (end, NONE, 'linear')])},
            'glow_fill': {'scale': keys('scale', grow + [(hit + 0.05, NONE, 'linear'), (end, NONE, 'linear')])},
            'glow_flash': {'scale': keys('scale', [(0, NONE, 'linear'), (hit - 0.05, NONE, 'linear'), (hit, FULL, 'linear'), (hit + 0.45, FULL, 'linear'), (hit + 0.95, flat(0.05), 'linear'), (hit + 1.0, NONE, 'linear'), (end, NONE, 'linear')])}}


def rise(at, end, tall=1.0, stay=0.45):
    """A track for something that bursts out of the ground in a tenth of a second, stays and sinks back."""
    return {'scale': keys('scale', [(0, (1, 0, 1), 'linear'), (at, (1, 0, 1), 'linear'), (at + 0.1, (1, 1.15 * tall, 1), 'linear'), (at + 0.2, (1, tall, 1), 'linear'),
                                    (at + 0.2 + stay, (1, tall, 1), 'linear'), (at + 0.5 + stay, (1, 0, 1), 'linear'), (end, (1, 0, 1), 'linear')])}


def floor():
    """A plain floor with block lines, only to look at a scene. It gives the scale and hides what is under the ground."""
    m = Packed('floor', {'x': '#77806e', 'y': '#6f7867', 'z': '#666f5f'}, 48, 48); m.bone('root', (0, 0, 0))
    for i in range(-4, 4):
        for j in range(-8, 4):
            n, at = f'floor_{i}_{j}', ((i * 48, 0, j * 48), (i * 48 + 48, 0, j * 48 + 48))
            if (i, j) == (-4, -8):
                m.cube('root', n, *at, {'up': 'x'}); first = n
                m.at(n, lambda x, y, z, face, now: 'z' if x % 16 == 0 or z % 16 == 0 else 'y' if (x // 16 + z // 16) % 2 else None, ('up',))
            else: m.clone('root', n, *at, first, {'up': 'up'})
    return m.bbmodel(m.png())


def player():
    """A plain figure of a player, only to look at a scene."""
    m = Packed('stand_in', {'a': '#c9c2b4', 'b': '#a89f8e', 'c': '#5f7f94', 'd': '#46606f'}, 128, 64)
    m.bone('root', (0, 0, 0)); m.bone('player', (0, 0, 0), 'root')
    m.cube('player', 'trunk', (-4, 12, -2), (4, 24, 2), {'all': 'c'}); m.cube('player', 'head', (-4, 24, -4), (4, 32, 4), {'all': 'a'})
    for s, k in (('r', 1), ('l', -1)):
        lo, hi = sorted((0, 3 * k)); m.bone(f'leg_{s}', (2 * k, 12, 0), 'player'); m.cube(f'leg_{s}', f'leg_{s}', (lo, 0, -2), (hi, 12, 2), {'all': 'd'})
        lo, hi = sorted((4 * k, 8 * k)); m.bone(f'arm_{s}', (6 * k, 22, 0), 'player'); m.cube(f'arm_{s}', f'arm_{s}', (lo, 12, -2), (hi, 24, 2), {'all': 'b'})
    return m
