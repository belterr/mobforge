# Shape and texture rules

`mobforge check` measures the rules marked *check*. You have to look for the others.

## Shape

- One model pixel is one texture pixel. A block is 16 px and a player is 32 px tall and 16 px wide with the arms.
- Cubes start and end on whole pixels (*check*). A cube may be 0 px thick on one axis, which makes it a plane.
- Use as few cubes as the shape allows. The outline comes from cubes, the detail from the texture.
- Never build a slope or a curve as a staircase of small cubes. Turn one bone or one cube.
- A cube turns on one axis by 22.5 or 45 degrees (*check*). A bone's rest pose turns on one axis (*check*). For two axes, put one bone inside another.
- Teeth, claws, spikes, fringes, bars, feathers and torn cloth are planes with cut-out pixels, not rows of tiny cubes.
- Foot claws are a plane at y = 0 in front of the foot. They never lie on top of the toe. The claws of a hanging hand go at the fingertips.
- Where two cubes overlap, every pair of parallel faces is at least 1 px apart (*check*). Legs and arms stick out 1 px from the body, or start 1 px inside it.
- Keep that distance while the creature moves (*check*). "Faces that flicker" below explains how.
- Hair, wings and cloth in layers get one depth per layer.

## Faces that flicker

When two faces are in one plane, the game shows now one and now the other. The check calls it `shared-plane`. This is what counts:

- **The same plane.** Less than 0.03 px between two parallel faces.
- **An overlap.** The whole rectangle of a face counts, also where its pixels are cut out, and also where a third cube hides it.
- **The same direction.** The two front sides of two cubes flicker. The back of one cube against the front of the next does not, because they hide each other. A plane counts in both directions.
- **Any pose.** It looks at the rest pose and at every 50 ms of every animation.

`error shared-plane: fore_r.east and hind_r.east: walk 0.5-0.6 s (2 poses)` means that the east sides of these two cubes are in one plane in the walk at that time.

Plan for it when you choose the sizes:

- Give the parts of a chain, such as a leg, a neck or a tail, a different width each, 1 px narrower or wider on every side. A joint turns about x, so the east and west sides stay in their planes in every pose.
- Give the front legs, the hind legs, the chest and the hips different outer sides in x. Legs that swing pass each other and the body.
- Make a part that ends inside another one stop 1 px before its far side.
- Put crossed planes, such as fire or grass, at angles that no side of the body has.
- Two planes in one line, such as the pieces of a wing, end where the next one starts, or one bone tilts by 1 or 2 degrees. Look at the picture for a gap between them.
- If two faces meet for one or two poses only, move the part a little faster or slower there, so it crosses between two steps.

## Texture

- At most 16 colours on a sheet (*check*). No pure black (*check*) and no half-transparent pixels unless the whole creature is a ghost (*check*).
- Use box UV for creatures: `Packed(..., box=True)`. Flat ground warnings leave it out. The sheet is a multiple of 16 on both sides (*check*).
- Each material has 3 to 5 shades. Start from the middle one and add a shadow and a light. Shift the hue between shades too.
- Top and front are lighter than bottom and back.
- Light comes from the top left.
- Every pixel has a purpose. Do not scatter noise. Break long edges with a few strokes of 2 to 4 px in a neighbouring shade.
- Do not draw shades in rings from the middle of a face outwards, or in straight parallel stripes that follow its edge.
- A material has to be recognizable without its shape: iron has hard light edges, cloth has long folds, stone has short cracks.
- Paint both sides of a cut-out plane so they agree. The south side is the mirror of the north side.

## Face

- Give the face the strongest contrast of the creature. Eyes need a light pixel against a dark one.
- Draw it at real size and judge it from `--focus` on the head and from the full view. A face that only reads close up is too fine.
- If the face has to move, make the jaw, the brows or the eyes bones of their own.
