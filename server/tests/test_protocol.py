"""The engine's messages and the SDK's replies must match protocol/*.schema.json."""

import json
import sys
from pathlib import Path

import jsonschema
import pytest

from arena import engine
from arena.config import Settings
from arena.registry import BotInfo, discover_bots, discover_maps
from tests.conftest import REPO, needs_engine

SCHEMAS = {
    name: json.loads((REPO / "protocol" / f"{name}.schema.json").read_text())
    for name in ("init", "ready", "turn", "reply", "end", "map", "replay")
}


@pytest.mark.parametrize("name", sorted(SCHEMAS))
def test_schemas_are_valid_json_schema(name: str) -> None:
    jsonschema.Draft202012Validator.check_schema(SCHEMAS[name])


def test_maps_match_the_map_schema() -> None:
    for path in (REPO / "maps").glob("*.json"):
        jsonschema.validate(json.loads(path.read_text()), SCHEMAS["map"])


@needs_engine
def test_engine_messages_match_schemas(
    settings: Settings, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    record = tmp_path / "messages.jsonl"
    monkeypatch.setenv("FROSTLINE_RECORD_PATH", str(record))
    recorder = BotInfo(
        name="recorder",
        display_name="Recorder",
        author="tests",
        language="custom",
        description="",
        avatar="builtin/penguin",
        folder=tmp_path,
        category="community",
        command=[sys.executable, str(REPO / "server" / "tests" / "fixtures" / "recorder_bot.py")],
    )
    opponent = discover_bots(settings)[0]["drifter"]
    engine.run_match(
        settings,
        (recorder, opponent),
        discover_maps(settings)["first-snow"],
        match_id="proto",
        seed=1,
        avatars=("builtin/penguin", "builtin/penguin"),
        max_turns=5,
    )

    messages = [json.loads(line) for line in record.read_text().splitlines()]
    assert [m["type"] for m in messages] == ["init"] + ["turn"] * 5 + ["end"]
    for message in messages:
        jsonschema.validate(message, SCHEMAS[message["type"]])


def test_sdk_replies_match_the_reply_schema() -> None:
    sys.path.insert(0, str(REPO / "bots" / "sdk" / "python"))
    from frostline_bot import Game

    rows = ["A......."] + ["........"] * 6 + [".......B"]
    init = {
        "you": 0,
        "seed": 1,
        "width": 8,
        "height": 8,
        "rows": rows,
        "max_turns": 10,
        "spawn_cost": 10,
        "max_units": 5,
        "bases": [[0, 0], [7, 7]],
    }
    game = Game(init)
    game.begin_turn(
        {
            "turn": 3,
            "units": [{"id": 1, "owner": 0, "x": 0, "y": 0}],
            "energy": [12, 0],
            "scores": [1, 1],
            "owners": ["0......."] + ["........"] * 6 + [".......1"],
        }
    )
    game.move(game.my_units[0], "E")
    game.spawn()
    jsonschema.validate(game.reply(), SCHEMAS["reply"])
    assert game.reply() == {"turn": 3, "orders": [{"unit": 1, "move": "E"}], "spawn": True}
