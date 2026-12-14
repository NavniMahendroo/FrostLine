# Bot protocol (version 1)

A bot is any program that reads lines from **stdin** and writes lines to **stdout**. Every message is one line of JSON.
The JSON Schemas in [protocol/](../protocol/) are the exact contract; this page explains them.

Three rules that catch everyone once:

- **Flush after every line.** Python: `print(..., flush=True)`. C++: `std::endl` or `std::flush`.
- **Never print debugging output to stdout.** Use stderr. The arena saves each bot's stderr to
  `data/logs/<match id>/`.
- **Reply within the time limit**, every turn, even if you have nothing to do: `{}` is a valid reply.

## 1. `init` (engine → bot, once)

```json
{"type":"init","protocol":1,"you":0,"seed":7,"width":16,"height":16,
 "rows":["................",".A.......#......", "..."],
 "bases":[[1,1],[14,14]],"players":["pebble","drifter"],
 "max_turns":300,"turn_ms":300,"spawn_cost":10,"max_units":50,"base_income":1,"crystal_income":1}
```

`you` is your player number (0 or 1). `rows` is the map using the symbols in [RULES.md](RULES.md). `seed` lets a
bot that uses randomness play the same way every time.

## 2. `ready` (bot → engine, within 3 seconds)

```json
{"type":"ready","name":"pebble"}
```

## 3. `turn` (engine → bot, every turn)

```json
{"type":"turn","turn":12,"you":0,"energy":[14,9],"scores":[40,38],
 "units":[{"id":1,"owner":0,"x":5,"y":7},{"id":2,"owner":1,"x":9,"y":9}],
 "owners":["00......","0.......","...", "......11"]}
```

The whole state comes every turn, so a bot doesn't need to remember anything. `owners` has one string per row:
`.` unowned, `0` or `1` for the owning player. `energy[you]` is your energy.

## 4. Reply (bot → engine, within `turn_ms`)

```json
{"turn":12,"orders":[{"unit":1,"move":"N"}],"spawn":true}
```

- `orders`: one entry per unit you want to move. `move` is `N`, `E`, `S`, `W` or `STAY`.
- `spawn`: `true` to buy a new unit this turn.
- `turn`: optional but recommended. If you echo the turn number, a reply that arrives late is recognised and skipped
  instead of being applied to the wrong turn.

Bad individual orders (unknown unit, misspelt direction) are skipped and counted, not punished. A reply that isn't
JSON at all is a strike.

## 5. `end` (engine → bot, once)

```json
{"type":"end","winner":0,"reason":"score","scores":[180,95]}
```

`winner` is `null` for a draw; `reason` is `score`, `draw` or `forfeit`. Exit when you receive it; the engine closes
your stdin and stops the process shortly after.

## Versioning

`protocol` in `init` is the version number. A change that would break existing bots bumps it, and the engine keeps
supporting the previous version for at least one release.
