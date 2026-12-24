"""NAME: what it is, in one line.

Order: the user's words.
Decided without asking: nothing yet.

  python mobs/NAME.py
"""
from mobforge.kit import Packed

PAL = {'x': '#9a9a9a'}      # a grey to replace

m = Packed('NAME', PAL, 64, 64, box=True)
m.bone('root', (0, 0, 0))
m.cube('root', 'body', (-4, 0, -4), (4, 8, 4), {'all': 'x'})

m.bone('hitbox', (0, 0, 0))
m.cube('hitbox', 'hitbox', (-4, 0, -4), (4, 8, 4), {})

if __name__ == '__main__':
    m.write()
