---
name: mobforge
description: Design, animate, check and preview Minecraft creatures and bosses for BetterModel with the mobforge repository. Use it to make a mob from an idea or a reference picture, to change its shape, texture, face or attacks, to add ground warnings, or to find why a model flickers or breaks a rule.
argument-hint: "[--loops N] what to make"
---

# Mob Forge

A creature is a Python script in `mobs/`. The script writes a `.bbmodel`, `mobforge check` tests it and `mobforge preview` draws it.
Run every command from the root of the repository. If `mobforge` is not a command, run `python -m pip install -e .` once.

Read these files when you reach their step:

- [kit.md](kit.md) before you write or change a script. It has the functions, the axes and a small creature that works.
- [rules.md](rules.md) before you choose shapes or colours.
- [attacks.md](attacks.md) only when the user orders an attack or a ground warning.

## Files you may change

- To make or change a creature, write only its own files: `mobs/<name>.py`, `mobs/<name>.areas.json` and one script for each ground warning the user orders. The scripts and `preview` write to `build/`.
- Do not change `mobforge/`, `tests/`, `tools/`, the README or this skill while you make a creature. Do not change the script of another creature.
- If a tool has a fault or lacks something, say what it is and ask. Change the tool only after the user agrees.

## The order decides the design

- Each creature is a new design. Take it only from what the user says and from the picture they give for it.
- Do not open other creatures in `mobs/` for ideas. Do not reuse their shapes, colours, faces, motions, attacks or warnings, unless the user names one to follow.
- An attack exists only if the user orders it. The same goes for an area on the ground, its warning, a teleport, a phase or a weapon. If you think one is missing, say so in one line and do not build it.
- The examples in these files and the grey boxes of `mobforge new` show how the tools work. They are not a style.
- A correction belongs to the creature it was made for.

## Method

1. **Write down the order.** Start the script with `mobforge new <name>`. Put the user's words at the top, then the size, the animations and what you decided yourself. Ask only about a choice that changes the design and that you cannot take from the order or the picture.
2. **Study the reference.** List every part you can see, its colour and its proportion to the head. Say which side is hidden and what you will put there. Copy the design, never the pixels. Tell the user if the picture is another artist's work, because the creature may need permission before it ships.
3. **Build the shape in flat colours.** Run the script and `mobforge preview`. Open `<name>-views.png` and compare it with the reference. Preview `<name>-preview.bbmodel` too, to see the size next to a player. Fix proportions now, because painting and animation depend on them.
4. **Paint it.** Start with the face. Preview again with `--focus` on the head.
5. **Animate it.** Make the animations of the order. If it names none, make `idle` and the way the creature moves, and say that you chose them. Preview each animation and open its `-frames.png`. It shows 8 moments spread over the animation, which can miss a fast motion, so name its moments with `--times`.
6. **Pass the check.** The script runs it and stops on an error. Fix the cause. Do not loosen a rule to make a model pass.
7. **Show it.** Send the views and the GIFs. Say what is weakest, what you decided yourself and what still needs a look in the game. End with one question at most.
8. **Repeat.** Change only what the user asked for. Keep the parts they approved.

Steps 3 to 6 are a loop. Do not show a creature you have not looked at after your last change.

## `--loops N`

The user writes `--loops 3` in the order to see how the design gets better, in 3 versions at most. After every loop they decide if you go on. It is a word for you, not an option of the `mobforge` command. Without it, repeat the loop until you would show the result, and keep only the last version.

1. Loop 1 is the first complete version: shape, texture and animations. It passes the check.
2. In each later loop, fix what the user asked for first, and then the weak points you named. Pass the check again. You may try a fix more than once. The loop ends when you save it.
3. End every loop by saving it in `build/<name>/loops/<number>/`: the script, the `.bbmodel`, the pictures of `preview` and any other file the script writes. The next run overwrites `build/<name>/preview/`, so save first. Do not change a saved loop afterwards, also when it has faults.
4. Add an entry for the loop to `build/<name>/loops/notes.md`, with what was wrong and what you changed.
5. **Stop and ask.** Send the picture of this loop and say:
   - which loop it is, such as 2 of 5, and what it fixed;
   - the two or three weakest points you see in the picture, which the next loop would fix;
   - one question: go on, stay with this version, or change something else?

   End your turn there. Do not start the next loop before the user answers.

- If the user stays with a version, it is the final one, also when loops are left. Do not fix anything else in it.
- If they prefer an earlier loop, copy its saved script back to `mobs/` and run it.
- Go on without asking only if the user told you to do all the loops in one go.
- After the last loop, say what is still weak. Do not make another version unless they ask for it.
- Use the same views and the same `--size` in every loop, so the pictures can be compared. The camera fits each version, so a wider one looks smaller. Say so if it happens.

## What to look for in the pictures

The check cannot see these faults:

- The face is hard to read, or an arm, a weapon or the hair covers it during an attack.
- The outline does not say what the creature is when you ignore the colours.
- A motion runs backwards. An attack goes to the front, which is north and -z.
- Feet slide or sink, or claws float above the ground. Each moment in `-frames.png` gives the lowest point of the parts in focus, in pixels, and the cube it belongs to. 0 is the ground. Trust that number, because the camera makes near parts look lower. `stand` in `kit.md` keeps feet on the ground.
- Two parts pass through each other.
- A part hangs in the air without a reason.
- The front, the side and the back do not look like the same creature.
- The creature has the wrong size next to the grey figure in the `-preview.bbmodel` copy. The figure is a player, 32 px tall.
- A hat, a hood or a brim hides the eyes. A player looks at a small creature from above, so check the `high` camera.

```
mobforge new <name> --base humanoid
mobforge preview build/<name>/<name>.bbmodel
mobforge preview build/<name>/<name>.bbmodel --focus hi_head
mobforge preview build/<name>/<name>-preview.bbmodel
mobforge preview build/<name>/<name>.bbmodel --animations attack --view side --times 1.0 1.05 1.1 1.2
```

`--base` is `blank`, `humanoid`, `winged` or `warning`. Without it the script starts blank. A base gives joints that pass the check, so use one only if the creature has that body, and change its sizes to fit the order.

The pictures go to `build/<name>/preview/`. The cameras are `front`, `corner`, `side`, `back` and `high`. `side` shows the creature's left. Use `high` for a ground warning.

A GIF of one animation takes a few seconds. Name the animations you changed instead of drawing all of them.

## Limits

- Human figures stay modest and dressed.
- Never install a model in a plugin or a server unless the user asks for it.
- Commit or push only when the user asks for it.
- `preview` shows shape, texture and movement. Light, particles, sounds, the distance at which it is seen and what the plugin does need a look on a test server. Say so instead of calling the creature finished.
- Blockbench is optional. Use it when the user wants to turn the model by hand. Close and open a regenerated file twice there, because it may show the old texture. Never save from it over a generated file.

## When the user corrects something

Fix that creature and leave the others alone. Change `rules.md`, `attacks.md` or `mobforge/check.py` only when the user says that the correction holds for every creature.
