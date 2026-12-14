# Architecture

Frostline Arena has one rule: **only the C++ engine plays matches.** Everything else either feeds it bots or reads the
replays it writes. That keeps the performance-sensitive, security-sensitive code small and lets most contributors work
in Python or plain JavaScript.

```text
  bots/ (any language)                engine/ (C++20)                       server/ (Python)            web/ (JS)
 +--------------------+   JSON line   +--------------------------+  spec   +-------------------+  REST  +-----------+
 | bot process A      | <-----------> | referee                  | <------ | arena.engine      | <----> | viewer    |
 | bot process B      |   per turn    |  - game rules (pure)     | ------> | arena.services    |        | studio    |
 +--------------------+               |  - time limits, strikes  | replay  | FastAPI routes    |        | leaderboard|
                                      |  - replay writer         |  file   | SQLite / Postgres |        +-----------+
                                      +--------------------------+         +-------------------+
```

## Engine (`engine/`)

| File | Responsibility |
| --- | --- |
| `types.hpp` | `Vec2`, `Direction`, `Tile`, version constants |
| `map.hpp/.cpp` | Parse map JSON; check symmetry and reachability |
| `game.hpp/.cpp` | `GameState::apply_turn`: the rules, with no I/O |
| `protocol.hpp/.cpp` | Build `init` / `turn` / `end` messages; parse replies leniently |
| `controller.hpp`, `process_controller.cpp` | Line-based connection to a bot; the real one uses reproc++ |
| `referee.hpp/.cpp` | Handshake, turn loop, deadlines, strikes, forfeits, replay JSON |
| `match_spec.hpp/.cpp` | Read the match spec file the CLI receives |
| `main.cpp` | `frostline-engine run | validate-map | version` |

Design choices worth knowing:

- **Determinism.** `apply_turn` iterates units in id order and tiles through ordered maps. The same map, bots and seed
  produce the same replay, which is what makes golden-replay tests possible.
- **Controllers.** The referee only knows the `Controller` interface. Tests use scripted fakes, so timeouts, crashes and
  garbage replies are tested without spawning processes.
- **Non-blocking pipes.** Every read and write waits through `poll()` with a deadline, so a frozen bot can't freeze the
  match.

## Server (`server/arena/`)

| Module | Responsibility |
| --- | --- |
| `config.py` | Paths and `FROSTLINE_*` settings |
| `registry.py` | Discover bots (`bot.toml`), maps and avatars from the folders |
| `engine.py` | Write a match spec, run the engine, parse its JSON output |
| `services.py` | `Arena`: play matches, apply Elo, list results, round robins |
| `db.py` | SQLAlchemy models: matches and ratings only |
| `pixelate.py` | Turn an uploaded picture into a palette-matched pixel sprite |
| `routes/` | Thin FastAPI routers; `schemas.py` defines request and response models |
| `cli.py` | The `arena` command |

The folders are the source of truth for bots and maps. The database only remembers what happened.

## Web (`web/`)

Plain ES modules, served as static files by the FastAPI app.

| File | Responsibility |
| --- | --- |
| `js/app.js` | Hash router |
| `js/api.js` | Fetch wrapper for `/api` |
| `js/replay.js` | Rebuilds ownership per frame and writes the play-by-play lines |
| `js/renderer.js` | Canvas drawing at integer pixel scale |
| `js/player.js` | Playback timing and the narration box |
| `js/pages/*.js` | One module per page |

## A match, end to end

1. The web app `POST`s `/api/matches` with two bot names and a map.
2. `Arena.play` resolves the bots and writes a match spec; `engine.run_match` runs `frostline-engine run spec.json`.
3. The engine starts both bot processes, plays every turn and writes `data/replays/<id>.json`.
4. The server stores the result, updates Elo, and returns the match with its replay URL.
5. The viewer downloads the replay and plays it back.
