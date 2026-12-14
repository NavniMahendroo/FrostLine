# Changelog

All notable changes are recorded here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

### Fixed

- Clang builds against libstdc++ 15 (Ubuntu 26.04 CI): doctest no longer includes `<ciso646>`, whose
  deprecation `#warning` failed `-Werror` builds.

## [0.1.1] - 2026-12-14

### Fixed

- Windows: bots no longer forfeit at turn 0 with "bot stopped reading its input". The engine now recognises
  Winsock's WSAEWOULDBLOCK as "no data yet" (seen with MinGW builds).
- Engine tests compile warning-free on Clang 22 (doctest's `__COUNTER__` no longer trips `-Wpedantic -Werror`).

### Added

- `engine-real-processes` CTest: two C++ bots play a real match on every OS in CI.
- `/take` and `/drop` issue commands, and an "Assigned to the linked issue" pull request check.

### Changed

- CI runs on pinned `ubuntu-26.04`, has job and test timeouts, only cancels superseded pull request runs, and uses clang-format 18.1.8 from PyPI.
- Contributing guide describes the fork-based workflow.

## [0.1.0] - 2026-12-13

### Added

- C++20 engine: rules, map validation (symmetry and reachability), referee with time limits and strikes, replay writer.
- Bot protocol v1 with JSON Schemas in `protocol/`.
- Python SDK and four Python bots (Pebble, Drifter, Magpie, Raider) plus the C++ starter bot Ironclad.
- Three maps: First Snow, Glacier Pass, Pine Hollow.
- `arena` CLI: doctor, build, list, play, check, tournament, new-bot, serve.
- FastAPI server with matches, replays, Elo leaderboard and avatar uploads.
- Web viewer with playback controls, narration and an avatar studio.
- Pixel-art avatars, tiles and effects.
- CI: engine on Linux, macOS and Windows, sanitizers, formatting, Python lint, types and tests, bot gauntlet.
