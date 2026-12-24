"""NAME: what it is, in one line.

Order: the user's words.
Decided without asking: nothing yet.

The grey boxes only show where the joints go. Every size, colour and motion comes from the order.

  python mobs/NAME.py
"""
from mobforge.kit import Packed

PAL = {'x': '#9a9a9a', 'y': '#7c7c7c'}      # greys to replace
GREY = {'all': 'x'}
ROOT, WRIST, TIP = 3, 19, 35                # how far each part of a wing reaches from the middle


def sided(k, x0, x1):
    """The two ends of a part in x, for its right side (k = 1), which is +x, or its left side (k = -1)."""
    return sorted((k * x0, k * x1))


m = Packed('NAME', PAL, 128, 128, box=True)
m.bone('root', (0, 0, 0))
m.bone('body', (0, 8, 0), 'root')
m.cube('body', 'body', (-4, 4, -6), (4, 12, 6), GREY)
m.bone('hi_head', (0, 10, -6), 'body')
m.cube('hi_head', 'head', (-3, 7, -12), (3, 13, -5), GREY)
# a wing has two bones with a plane behind each. Both planes and the wrist are at y = 9, so no gap opens when it bends
for s, k in (('r', 1), ('l', -1)):
    a, b = sided(k, ROOT, WRIST)
    m.bone(f'wing_{s}', (k * ROOT, 10, -1), 'body')
    m.cube(f'wing_{s}', f'wing_{s}', (a, 8, -3), (b, 11, 0), GREY)
    m.cube(f'wing_{s}', f'skin_{s}', (a, 9, -1), (b, 9, 12), {'up': 'y', 'down': 'y'})
    a, b = sided(k, WRIST, TIP)
    m.bone(f'hand_{s}', (k * WRIST, 9, -1), f'wing_{s}')
    m.cube(f'hand_{s}', f'hand_{s}', (a, 9, -2), (b, 10, -1), GREY)
    m.cube(f'hand_{s}', f'hand_skin_{s}', (a, 9, -1), (b, 9, 12), {'up': 'y', 'down': 'y'})

m.bone('hitbox', (0, 0, 0))
m.cube('hitbox', 'hitbox', (-6, 0, -6), (6, 14, 6), {})

if __name__ == '__main__':
    m.write()
