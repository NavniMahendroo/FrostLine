# Instructions for coding agents

This file tells AI coding agents how to work in this repository. Humans: see [CONTRIBUTING.md](CONTRIBUTING.md). Every
change must also follow [AI_POLICY.md](AI_POLICY.md): a human submits and explains it.

## Layout

- `engine/` C++20. `include/frostline/*.hpp` (public headers) and `src/*.cpp`. Rules live in `game.cpp` and must stay
  pure (no I/O). Bot processes go through the `Controller` interface; only `process_controller.cpp` touches reproc++.
- `server/arena/` Python 3.11+. `engine.py` is the only module that runs the engine. `services.py` holds app logic;
  `routes/` stay thin. Settings come from `config.py` (`FROSTLINE_*` environment variables).
- `web/` plain ES modules, no build step, no framework, no new dependencies.
- `bots/` each bot is a folder with `bot.toml`. The Python SDK is `bots/sdk/python/frostline_bot.py` (standard library
  only).
- `protocol/*.schema.json` is the contract for bot messages and replays. Change it together with the engine, the SDK
  and `docs/PROTOCOL.md`.

## Commands

```bash
arena build                                  # cmake configure + build + ctest
cd server && pytest                          # all Python tests (integration tests need the built engine)
ruff format . && ruff check .                # Python style, from the repo root
cd server && mypy                            # strict typing for server/arena
clang-format --dry-run --Werror engine/src/*.cpp engine/include/frostline/*.hpp engine/tests/*.cpp
npx prettier@3 --check "web/**/*.{js,css,html}"
arena check                                  # map validation + bot gauntlet
```

## Code Review Rules

### Engine

- Flag any change to `engine/src/game.cpp` that adds clocks, randomness or unordered iteration: matches must stay
  deterministic, or golden replays and fair ratings break.
- Flag rule changes that don't also update `engine/tests/`, the golden files in `server/tests/golden/` and
  `docs/RULES.md` in the same pull request.

### Server and protocol

- Flag file paths built from request data without validation (match ids, avatar names): path traversal is the main
  risk in this API.
- Flag changes to bot-facing messages that don't update `protocol/*.schema.json` and `docs/PROTOCOL.md`.

Leave formatting and lint to CI.

## Rules of thumb

- Keep the engine deterministic: no clocks, randomness or unordered iteration in `game.cpp`.
- A rules change needs: engine tests, regenerated golden files (`FROSTLINE_UPDATE_GOLDEN=1`), and `docs/RULES.md`.
- Don't add dependencies without an issue that agrees to it.
- Comments explain why, not what. Match the existing tone.
- Never commit `build/`, `data/`, uploaded avatars or secrets.
