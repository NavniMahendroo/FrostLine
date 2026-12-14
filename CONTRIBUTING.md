# Contributing to Frostline Arena

Thanks for helping. This guide covers setup, how to pick work, what a good pull request looks like, and how review
works. If anything here is unclear, open a discussion; unclear docs are bugs too.

## Set up

Follow the [Quick start](README.md#quick-start). Before your first change, make sure these pass on your machine:

```bash
arena build          # C++ build + engine unit tests
cd server && pytest  # Python tests
arena check          # maps + bot gauntlet
```

## Pick something to work on

| Label | Meaning | Points in programs that score merges |
| --- | --- | --- |
| `good first issue` | Small, well-described, touches one area | Easy |
| `level: medium` | A feature or fix across a few files | Medium |
| `level: hard` | Engine, protocol or infrastructure work; talk to a maintainer first | Hard |
| `area: engine` / `server` / `web` / `bots` / `maps` / `assets` / `docs` / `ci` | Where the change lives | |

Program labels (for example a winter-of-code season label) are added by maintainers.

**Claiming an issue**

- Comment `/take` on the issue. A bot assigns it to you if it's free and you have fewer than two open assigned issues. `level: hard` issues are assigned by a maintainer after you describe your approach.
- Comment `/drop` if you can't continue. A pull request only passes CI if you are assigned to the issue it closes.
- At most **two open assigned issues** per person. Finish or release one before taking another.
- No activity for **7 days** and the issue goes back to the pool. We ping on day 5.
- During programs, at most **two Easy issues** per person count, so everyone gets a turn at the easy ones.
- Bots and maps don't need an issue: one original bot and one original map per person are always welcome.

## Make the change

- Fork the repository, clone your fork, and branch from `main`: `git checkout -b fix/scrubber-keyboard`. Nobody pushes to this repository's `main` directly; every change arrives as a pull request from a fork.
- Install the pinned formatter with the dev tools: `pip install -e "server[dev]"` (includes clang-format 18.1.8).
- Keep pull requests small and about one thing. Two small PRs review faster than one big one.
- Follow the style of the file you're editing. Formatters settle the rest:

```bash
ruff format . && ruff check .                                    # Python
clang-format -i engine/src/*.cpp engine/include/frostline/*.hpp  # C++
npx prettier@3 --write "web/**/*.{js,css,html}"                  # web
```

- Add or update tests. Engine rules → `engine/tests/`, server → `server/tests/`.
- If you change the rules on purpose, regenerate golden replays: `FROSTLINE_UPDATE_GOLDEN=1 pytest tests/test_golden.py`
  and explain why in the PR.
- Update docs when behaviour changes (`docs/RULES.md` and `docs/PROTOCOL.md` especially).

### Adding a bot

1. `arena new-bot your-bot` (or `--lang cpp`). Your bot lives in `bots/community/your-bot/`.
2. Edit the strategy, fill in `description` in `bot.toml`, and choose an `avatar`.
3. `arena check your-bot` must pass: no crashes, timeouts or malformed replies as either player.
4. It must be your own strategy, not a renamed copy of an existing bot.

### Adding a map

1. Copy a file in `maps/`, keep it between 8x8 and 64x64, and draw with `. # T * A B`.
2. It must be symmetric (A and B swap places) and every crystal must be reachable.
3. `arena check --maps-only` validates it.

### Adding an avatar

Draw a 16x16 sprite in `scripts/generate_assets.py` or add a PNG to `assets/avatars/community/`. See
[docs/MAPS_AND_ASSETS.md](docs/MAPS_AND_ASSETS.md) for size and palette rules. Only submit art you made or that is
CC0 / CC BY licensed, and credit it in `assets/CREDITS.md`.

## Open the pull request

- Title in [Conventional Commits](https://www.conventionalcommits.org/) form: `feat(web): add a turn scrubber`,
  `fix(engine): ...`, `docs: ...`, `bot: add frostbite`, `map: add twin-lakes`. CI checks this.
- Link the issue (`Closes #12`) and fill in the template, including the AI disclosure.
- CI must be green. If a check fails and you can't tell why, ask in the PR; we'll help.

## Review

- A maintainer responds within **72 hours**, often sooner.
- We review the idea and the design; CI checks that it works. Expect questions and small change requests; they're
  normal, not a rejection.
- Please answer review comments yourself, in your own words.
- We squash-merge, so your PR title becomes the commit message.

## Where to ask

Use GitHub Discussions for questions and ideas, issues for bugs and planned work. Please don't DM maintainers asking
for reviews; the queue is public and first come, first served.
