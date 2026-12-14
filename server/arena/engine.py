"""Runs the C++ engine as a subprocess. This is the only module that talks to it."""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from arena.config import Settings
from arena.registry import BotInfo, MapInfo

# Headroom on top of the worst case (every turn timing out) before we kill the engine.
_EXTRA_SECONDS = 30


class EngineError(RuntimeError):
    """The engine is missing, crashed, or rejected the match spec."""


@dataclass(frozen=True)
class MatchResult:
    winner: int | None
    reason: str
    scores: list[int]
    turns: int
    faults: list[dict[str, Any]] = field(default_factory=list)
    replay_path: Path | None = None


def require_engine(settings: Settings) -> Path:
    path = settings.engine_path
    if not path.is_file():
        raise EngineError(f"engine not found at {path}. Build it first with: arena build")
    return path


def _bot_env(settings: Settings) -> dict[str, str]:
    """Environment for the engine; bots inherit it. Puts the Python SDK on the import path."""
    env = os.environ.copy()
    existing = env.get("PYTHONPATH")
    env["PYTHONPATH"] = os.pathsep.join([str(settings.sdk_dir), *([existing] if existing else [])])
    env["PYTHONUNBUFFERED"] = "1"
    return env


def _run_engine(settings: Settings, args: list[str], timeout: float) -> list[dict[str, Any]]:
    engine = require_engine(settings)
    try:
        proc = subprocess.run(
            [str(engine), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=_bot_env(settings),
            cwd=settings.root,
        )
    except subprocess.TimeoutExpired as exc:
        raise EngineError(f"engine did not finish within {timeout:.0f}s") from exc
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if not lines:
        raise EngineError(f"engine produced no output (exit code {proc.returncode}): {proc.stderr.strip()}")
    try:
        return [json.loads(line) for line in lines]
    except json.JSONDecodeError as exc:
        raise EngineError(f"engine output is not JSON: {lines[-1][:200]}") from exc


def engine_version(settings: Settings) -> str | None:
    try:
        return str(_run_engine(settings, ["version"], timeout=10)[0]["engine"])
    except (EngineError, OSError, KeyError):
        return None


def validate_maps(settings: Settings, paths: list[Path]) -> list[dict[str, Any]]:
    return _run_engine(settings, ["validate-map", *map(str, paths)], timeout=30)


def run_match(
    settings: Settings,
    bots: tuple[BotInfo, BotInfo],
    game_map: MapInfo,
    *,
    match_id: str,
    seed: int,
    avatars: tuple[str, str],
    turn_ms: int | None = None,
    max_turns: int | None = None,
    save_replay: bool = True,
) -> MatchResult:
    """Plays one match and returns its result. The replay lands in data/replays/<match_id>.json."""
    for bot in bots:
        if not bot.available:
            raise EngineError(f"bot {bot.name!r} is not available: {bot.unavailable_reason}")

    settings.ensure_data_dirs()
    turn_ms = turn_ms or settings.turn_ms
    replay_path = settings.replays_dir / f"{match_id}.json"
    spec: dict[str, Any] = {
        "map": str(game_map.path),
        "seed": seed,
        "turn_ms": turn_ms,
        "bots": [
            {"name": bot.name, "command": bot.command, "cwd": str(bot.folder), "meta": {"avatar": avatar}}
            for bot, avatar in zip(bots, avatars, strict=True)
        ],
        "log_dir": str(settings.logs_dir / match_id),
    }
    if save_replay:
        spec["replay"] = str(replay_path)
    if max_turns is not None:
        spec["rules"] = {"max_turns": max_turns}

    turns = max_turns or 300
    timeout = turns * turn_ms * 2 / 1000 + _EXTRA_SECONDS

    # delete=False + manual cleanup: Windows cannot reopen a file that is still open.
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8") as handle:
        json.dump(spec, handle)
        spec_path = Path(handle.name)
    try:
        summary = _run_engine(settings, ["run", str(spec_path)], timeout=timeout)[-1]
    finally:
        spec_path.unlink(missing_ok=True)

    if not summary.get("ok"):
        raise EngineError("; ".join(summary.get("errors", ["unknown engine error"])))
    return MatchResult(
        winner=summary["winner"],
        reason=summary["reason"],
        scores=list(summary["scores"]),
        turns=int(summary["turns"]),
        faults=list(summary["faults"]),
        replay_path=replay_path if save_replay else None,
    )
