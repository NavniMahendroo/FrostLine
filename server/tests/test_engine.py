"""Integration tests: the Python wrapper driving the real engine with real bots."""

import json
from pathlib import Path

import jsonschema

from arena import engine
from arena.config import Settings
from arena.registry import discover_bots, discover_maps
from tests.conftest import REPO, needs_engine

pytestmark = needs_engine


def play(
    settings: Settings, a: str, b: str, match_id: str, seed: int = 3, turns: int = 60
) -> engine.MatchResult:
    bots = discover_bots(settings)[0]
    return engine.run_match(
        settings,
        (bots[a], bots[b]),
        discover_maps(settings)["first-snow"],
        match_id=match_id,
        seed=seed,
        avatars=(bots[a].avatar, bots[b].avatar),
        max_turns=turns,
    )


def test_match_produces_a_valid_replay(settings: Settings) -> None:
    result = play(settings, "pebble", "drifter", "m1")
    assert result.turns == 60
    assert result.faults == []
    assert result.reason in {"score", "draw"}
    assert result.replay_path is not None and result.replay_path.is_file()

    replay = json.loads(result.replay_path.read_text())
    schema = json.loads((REPO / "protocol" / "replay.schema.json").read_text())
    jsonschema.validate(replay, schema)
    assert len(replay["frames"]) == 61
    assert replay["players"][0]["meta"]["avatar"] == "builtin/snow-hare"


def test_same_seed_same_match(settings: Settings) -> None:
    first = json.loads(play(settings, "drifter", "magpie", "r1", seed=9).replay_path.read_text())  # type: ignore[union-attr]
    second = json.loads(play(settings, "drifter", "magpie", "r2", seed=9).replay_path.read_text())  # type: ignore[union-attr]
    assert first["frames"] == second["frames"]


def test_cpp_and_python_bots_can_meet(settings: Settings) -> None:
    result = play(settings, "ironclad", "raider", "x1")
    assert result.faults == []


def test_bot_stderr_is_logged(settings: Settings) -> None:
    play(settings, "ironclad", "pebble", "log1", turns=5)
    logs = list((settings.logs_dir / "log1").glob("*.log"))
    assert any("ironclad" in p.name for p in logs)


def test_all_maps_validate(settings: Settings) -> None:
    results = engine.validate_maps(settings, sorted(settings.maps_dir.glob("*.json")))
    assert all(r["ok"] for r in results), results


def test_broken_map_reports_errors(settings: Settings, tmp_path: Path) -> None:
    broken = tmp_path / "broken.json"
    broken.write_text(json.dumps({"name": "broken", "rows": ["A......."] + ["........"] * 7}))
    [result] = engine.validate_maps(settings, [broken])
    assert not result["ok"]
    assert any("'B' base" in e for e in result["errors"])


def test_engine_version_is_reported(settings: Settings) -> None:
    assert engine.engine_version(settings) == "0.1.0"
