"""NAME: the ground warning of an attack that the user ordered.

Order: the user's words.
Creature and animation: which attack it belongs to.
Decided without asking: nothing yet.

The grey circle only shows how the layers work. The shape, the size, the drawing and the time come from the order.

  python mobs/NAME.py
"""
from mobforge.ground import layers, polar, timed
from mobforge.kit import Packed

PAL = {'x': '#9a9a9a', 'y': '#5f5f5f'}                      # greys to replace
ANIMATION, HIT, END, RADIUS = 'attack', 1.0, 2.2, 32        # the name in the creature. END is later than HIT + 1

m = Packed('NAME', PAL, 128, 128)


def edge(x, z):
    """The outline, at full size from the start. x and z are pixels from the centre."""
    return 'x' if RADIUS - 2 < polar(x, z)[0] <= RADIUS else '.'


def disc(key):
    """What grows from the centre and meets the outline at the blow."""
    return lambda x, z: key if polar(x, z)[0] <= RADIUS - 2 else '.'


layers(m, RADIUS, edge, disc('y'), disc('x'))       # the outline, the fill and the blow
m.animation(ANIMATION, END, timed(HIT, END), 'once')

if __name__ == '__main__':
    m.write()
