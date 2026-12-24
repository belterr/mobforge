# Ask for a mob

[Back to the start](../README.md)

The repository includes a **skill** called `mobforge`. It is a set of instructions for an AI assistant. You say what you want. The assistant writes the script, runs the check, looks at the pictures, fixes what is weak and shows you the result.

1. Install Mob Forge as the [first page](../README.md#start) says. The skill comes with the repository, so there is nothing else to install.
2. Open your assistant in the root of the repository.
3. Type `/mobforge` and your order. You can add a reference picture.
4. Say what you want to change. It keeps the parts you approved.

```
/mobforge a frog with slime
```

```
/mobforge a stone guard, 3 blocks tall, with moss on its shoulders.
It stands, walks and hits the ground with both fists.
Warn players with a circle on the ground before the hit.
```

## Ask for several loops

Add `--loops` and the most versions you want. Each one fixes the weakest points of the one before:

```
/mobforge --loops 3 a dragonscale sword
```

![The three versions of the dragonscale sword, each from the front and from the corner](sword.png)

That order in three loops. Loop 2 made the scales read as scales. Loop 3 gave the guard a real eye and curved horns, and the blade a longer point.

**You decide after every loop.** The assistant stops, sends you the picture and tells you the faults it found. Then you choose:

- **Go on.** The next loop fixes those faults.
- **Stay with this version.** You do not have to use all the loops.
- **Change something else.** Your corrections come first in the next loop.
- **Go back** to an earlier loop. All of them are saved in `build/<name>/loops/`, with their pictures and notes.

To get all the loops without questions, say so in the order. Without `--loops` it repeats until the result is good enough to show, and keeps only the last version.

## What to put in the order

| Say | If you leave it out |
|---|---|
| What it is, or a picture of it | There is no design without this |
| Its size | The assistant picks one and tells you |
| Its animations | You get `idle` and the way it moves |
| Its attacks and ground warnings | It has none |

## The rules it follows

- **Each mob is new.** The design comes only from your words and your picture, not from other mobs.
- **Attacks only when you order them.** The same goes for areas on the ground, teleports and phases.
- **It writes only the files of that mob.** If a tool has a fault, it tells you and asks before it changes anything.
- **It does not commit, push or install** a mob on a server unless you ask.
- **It looks before it shows.** It also says what is weakest and what still needs a look in the game.

## What is inside

| Page | Contents |
|---|---|
| [SKILL.md](../.claude/skills/mobforge/SKILL.md) | The method, step by step, and the rules above |
| [kit.md](../.claude/skills/mobforge/kit.md) | The functions, the axes and a small creature that works |
| [rules.md](../.claude/skills/mobforge/rules.md) | Shapes, colours and how to avoid faces that flicker |
| [attacks.md](../.claude/skills/mobforge/attacks.md) | Attacks and ground warnings. It is read only when you order one |
