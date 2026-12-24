"""NAME: what it is, in one line.

Order: the user's words.
Decided without asking: nothing yet.

The grey boxes only show where the joints go. Every size, colour and motion comes from the order.

  python mobs/NAME.py
"""
from mobforge.kit import Packed

PAL = {'x': '#9a9a9a'}      # a grey to replace
GREY = {'all': 'x'}
HIP, KNEE, SHOULDER, ELBOW = 12, 6, 22, 16


def sided(k, x0, x1):
    """The two ends of a part in x, for its right side (k = 1), which is +x, or its left side (k = -1)."""
    return sorted((k * x0, k * x1))


m = Packed('NAME', PAL, 64, 64, box=True)
m.bone('root', (0, 0, 0))
m.bone('body', (0, HIP, 0), 'root')
m.cube('body', 'body', (-5, 11, -3), (5, 24, 3), GREY)
m.bone('hi_head', (0, 24, 0), 'body')
m.cube('hi_head', 'head', (-4, 24, -4), (4, 32, 4), GREY)
# the sides of the two halves of a limb are 1 px apart, so they never share a plane when the joint bends
for s, k in (('r', 1), ('l', -1)):
    a, b = sided(k, 6, 11)
    m.bone(f'arm_{s}', (k * 8, SHOULDER, 0), 'body')
    m.cube(f'arm_{s}', f'arm_{s}', (a, ELBOW - 1, -3), (b, 23, 2), GREY)
    a, b = sided(k, 7, 10)
    m.bone(f'fore_{s}', (k * 8, ELBOW, 0), f'arm_{s}')
    m.cube(f'fore_{s}', f'fore_{s}', (a, 9, -2), (b, 17, 1), GREY)
    a, b = sided(k, 0, 4)
    m.bone(f'leg_{s}', (k * 2, HIP, 0), 'root')
    m.cube(f'leg_{s}', f'leg_{s}', (a, KNEE, -2), (b, HIP, 2), GREY)
    a, b = sided(k, 1, 5)
    m.bone(f'shin_{s}', (k * 2, KNEE, 0), f'leg_{s}')
    m.cube(f'shin_{s}', f'shin_{s}', (a, 0, -3), (b, 7, 3), GREY)

m.bone('hitbox', (0, 0, 0))
m.cube('hitbox', 'hitbox', (-6, 0, -6), (6, 32, 6), {})

if __name__ == '__main__':
    m.write()
