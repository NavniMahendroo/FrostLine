# Writing a bot

This walkthrough takes about 15 minutes and ends with a bot that beats Drifter.

## 1. Create it

```bash
arena new-bot frostbite
```

That copies the Python starter into `bots/community/frostbite/`:

```text
bots/community/frostbite/
├── bot.toml   # name, language, avatar, description
└── bot.py     # your strategy
```

For C++, use `arena new-bot frostbite --lang cpp`, then `arena build` after each change.

## 2. Read the starter

`bot.py` is short. The `play` function runs once per turn:

```python
def play(game: Game) -> None:
    reserved = set()
    for unit in game.my_units:
        route = game.path_to(unit.pos, lambda p: game.owner_at(p) != game.me and p not in reserved)
        if route:
            direction, goal, _ = route
            reserved.add(goal)
            game.move(unit, direction)
    if game.can_spawn:
        game.spawn()
```

Useful parts of `Game` (see [bots/sdk/python/frostline_bot.py](../bots/sdk/python/frostline_bot.py)):

| Member | Meaning |
| --- | --- |
| `game.me`, `game.enemy` | Player numbers |
| `game.my_units`, `game.enemy_units` | Lists of `Unit(id, owner, x, y)` |
| `game.my_energy`, `game.can_spawn` | Economy |
| `game.crystals`, `game.my_base`, `game.enemy_base` | Fixed map features |
| `game.owner_at(pos)` | `0`, `1` or `None` |
| `game.is_safe(pos)` | Walkable and not the enemy base |
| `game.path_to(start, is_goal, max_dist=None)` | Nearest goal by BFS: `(first step, goal, distance)` or `None` |
| `game.move(unit, "N")`, `game.spawn()` | Orders |
| `log(...)` | Debug output to stderr (never use `print`) |

## 3. Try it

```bash
arena play frostbite drifter
arena serve          # then open the Watch link the play command printed
```

## 4. Ideas to beat the reference bots

- **Value crystals.** They pay every turn for the rest of the match. Magpie wins a lot this way.
- **Guard what you have.** A unit standing on your crystal turns a lone raider into an even trade.
- **Move in pairs.** Two units on a tile beat one; the survivor keeps the tile.
- **Mind the base.** Your base is safe; the enemy base destroys your units.

## 5. Check and submit

```bash
arena check frostbite
```

This plays short matches against Drifter and Pebble from both sides. Your bot must finish them without crashing,
timing out or sending malformed replies. Then fill in `description` in `bot.toml` and open a pull request titled
`bot: add frostbite`.

## Other languages

Any language works if it can read stdin and write stdout. Add a `bot.toml` with `language = "custom"` and a `command`:

```toml
name = "nodebot"
language = "custom"
command = ["node", "bot.js"]
description = "My JavaScript bot."
```

The command runs with your bot's folder as the working directory. See [PROTOCOL.md](PROTOCOL.md) for the messages.
