<h1><img src="docs/banner.png" alt="Mob Forge"></h1>

**Say what you want, and get a Minecraft creature.** Mob Forge is a skill for AI assistants and a set of commands. The assistant builds the model with them, looks at it and fixes what is weak. You can also [write a creature by hand](docs/by-hand.md).

![Five versions of a frog, each better than the one before](docs/strip.png)

The order was "a frog with slime". These are its five versions. [See what changed in each one](docs/frog.md).

## How it works

1. **You ask.** Use your own words, and a reference picture if you have one.
2. **The assistant writes a Python script** with the shape, the texture and the animations.
3. **Mob Forge checks the model** in every pose. It finds faces that flicker, stretched pixels and other faults that are hard to see.
4. **Mob Forge draws it**, so the assistant sees its own work and can fix it.
5. **You see the pictures** and say what to change.

You do not need Blockbench or a running game for any of this.

## Start

You need Python 3.11 or newer, Git, and an AI coding assistant that runs commands and reads skills.

**1. Install it**

```
git clone https://github.com/belterr/mobforge.git
cd mobforge
python -m pip install -e .
```

**2. Open your assistant in that folder and ask**

```
/mobforge a frog with slime
```

## What to ask for

A longer order leaves less for the assistant to decide:

```
/mobforge a stone guard, 3 blocks tall, with moss on its shoulders.
It stands, walks and hits the ground with both fists.
```

| Say | If you leave it out |
|---|---|
| What it is, or a picture of it | There is no design without this |
| Its size | The assistant picks one and tells you |
| Its animations | You get `idle` and the way it moves |
| Its attacks | It has none |

Each creature comes only from your order. The assistant does not copy other mobs or add attacks by itself. [All the rules it follows](docs/skill.md#the-rules-it-follows).

## What you get

Everything is in `build/<name>/`:

| File | What it is |
|---|---|
| `<name>.bbmodel` | The model with its texture and animations. BetterModel loads it and Blockbench opens it |
| `<name>-preview.bbmodel` | The same model next to a figure the size of a player |
| `preview/` | Pictures from four sides, and a GIF of each animation |

The script stays in `mobs/<name>.py`, so you can change the creature later.

## Make it better in loops

Add `--loops` and the most versions you want:

```
/mobforge --loops 3 a dragonscale sword
```

![A dragonscale sword in three loops](docs/sword.png)

After each loop the assistant stops, shows you the result and names its faults. You choose:

- **Go on**, and the next loop fixes them.
- **Stay** with this version, also when loops are left.
- **Change something else** first.
- **Go back** to an earlier loop. All of them are saved.

## Blocks and items

It was made for creatures, but it also models blocks and items. This is a ruby ore that sparkles while you mine it, and the ruby it drops:

<img src="docs/ruby.gif" alt="A ruby ore that sparkles while it is mined, and the ruby it drops" width="560">

A block is a BetterModel model, like a creature. An item needs resource pack files, which its script has to write. [More about blocks and items](docs/commands.md#blocks-and-items).

## Put your creature in the game

You need a Paper server with [BetterModel](https://github.com/toxicity188/BetterModel). Use a test server first.

1. Copy `<name>.bbmodel` to `plugins/BetterModel/models/`.
2. Run `/bettermodel reload`.
3. Give players the resource pack that BetterModel writes. Without it they see nothing.
4. Run `/bettermodel spawn <name>`.

## What it does not do

- It does not move the creature in the game. A plugin has to make it walk, pick targets and deal damage.
- It does not tell you if the creature looks good. The check finds only technical faults.
- Its pictures do not show light, particles or sounds. For those you need the game.

The models on this page pass the check, but they have not been tried in the game yet.

## More

| Page | For what |
|---|---|
| [Ask for a mob](docs/skill.md) | Better orders, loops and the rules the assistant follows |
| [Write a mob by hand](docs/by-hand.md) | The steps, a whole script and the tools for bigger mobs |
| [Commands and rules](docs/commands.md) | `new`, `preview`, `check`, every rule and the limits |
| [One frog, five loops](docs/frog.md) | What was wrong and what changed in each version |

## Support

- [Discord](https://discord.belterr.dev/): ask for help, report a fault or show what you made.
- [belterr.dev](https://belterr.dev): the community and its other Minecraft plugins.

If the check or a command fails, send the command and the text of the error.

## License

You may use, change and share Mob Forge for free, but you may not sell it. The [license](LICENSE) is MIT with the Commons Clause.
