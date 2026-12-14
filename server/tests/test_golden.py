"""Golden replays: a fixed match must replay exactly the same, turn for turn.

If you change the rules on purpose, regenerate the expected files and commit them:

    FROSTLINE_UPDATE_GOLDEN=1 pytest tests/test_golden.py   (PowerShell: $env:FROSTLINE_UPDATE_GOLDEN=1)

A failure without a rules change means the engine stopped being deterministic.
"""

import hashlib
import json
import os
from pathlib import Path

import pytest

from arena import engine
from arena.config import Settings
from arena.registry import discover_bots, discover_maps
from tests.conftest import needs_engine

GOLDEN_DIR = Path(__file__).parent / "golden"
CASES = [
    ("magpie", "pebble", "first-snow", 7),
    ("raider", "ironclad", "glacier-pass", 11),
]


def frames_digest(frames: list[object]) -> str:
    canonical = json.dumps(frames, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(canonical.encode()).hexdigest()


@needs_engine
@pytest.mark.parametrize(("bot_a", "bot_b", "map_slug", "seed"), CASES)
def test_golden_replay(settings: Settings, bot_a: str, bot_b: str, map_slug: str, seed: int) -> None:
    bots = discover_bots(settings)[0]
    result = engine.run_match(
        settings,
        (bots[bot_a], bots[bot_b]),
        discover_maps(settings)[map_slug],
        match_id="golden",
        seed=seed,
        avatars=("builtin/penguin", "builtin/penguin"),
        max_turns=150,
    )
    assert result.faults == [], "a golden match must not have timeouts; is the machine overloaded?"
    replay = json.loads(result.replay_path.read_text())  # type: ignore[union-attr]
    actual = {
        "scores": result.scores,
        "winner": result.winner,
        "frames_sha256": frames_digest(replay["frames"]),
    }

    path = GOLDEN_DIR / f"{bot_a}-vs-{bot_b}-{map_slug}-{seed}.json"
    if os.environ.get("FROSTLINE_UPDATE_GOLDEN") == "1":
        path.write_text(json.dumps(actual, indent=2) + "\n")
        pytest.skip(f"golden file written: {path.name}")
    assert path.exists(), f"{path.name} is missing; create it with FROSTLINE_UPDATE_GOLDEN=1"
    assert actual == json.loads(path.read_text())
