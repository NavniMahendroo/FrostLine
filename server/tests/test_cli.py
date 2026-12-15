import json
import shutil

import pytest

from arena import cli
from arena.config import Settings
from arena.registry import discover_bots
from tests.conftest import REPO, needs_engine


def run(settings: Settings, monkeypatch: pytest.MonkeyPatch, *args: str) -> int:
    monkeypatch.setattr(cli, "load_settings", lambda: settings)
    return cli.main(list(args))


def test_list(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(settings, monkeypatch, "list") == 0
    out = capsys.readouterr().out
    assert "pebble" in out and "first-snow" in out


def test_list_json(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(settings, monkeypatch, "list", "--json") == 0
    data = json.loads(capsys.readouterr().out)
    assert any(bot["name"] == "pebble" and bot["available"] is True for bot in data["bots"])
    assert any(m["slug"] == "first-snow" and m["width"] > 0 and m["height"] > 0 for m in data["maps"])
    assert any(avatar["id"] == "builtin/penguin" for avatar in data["avatars"])
    assert data["problems"] == []


def test_list_json_reports_problems_without_breaking_json(
    fake_repo: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    broken = fake_repo.bots_dir / "community" / "broken"
    broken.mkdir(parents=True)
    (broken / "bot.toml").write_text("name = 'broken'\n", encoding="utf-8")

    assert run(fake_repo, monkeypatch, "list", "--json") == 0
    data = json.loads(capsys.readouterr().out)
    assert data["bots"] == []
    assert len(data["problems"]) == 1


@pytest.mark.parametrize(("lang", "source"), [("python", "bot.py"), ("cpp", "bot.cpp")])
def test_new_bot_scaffold(
    fake_repo: Settings, monkeypatch: pytest.MonkeyPatch, lang: str, source: str
) -> None:
    for starter in ("starter-python", "starter-cpp"):
        shutil.copytree(REPO / "bots" / starter, fake_repo.bots_dir / starter)
    assert run(fake_repo, monkeypatch, "new-bot", "frost-bite", "--lang", lang) == 0

    folder = fake_repo.bots_dir / "community" / "frost-bite"
    assert '"frost-bite"' in (folder / source).read_text()
    bots, problems = discover_bots(fake_repo)
    assert problems == []
    assert bots["frost-bite"].category == "community"
    if lang == "cpp":
        assert "frost_bite" in (folder / "CMakeLists.txt").read_text()


def test_new_bot_refuses_bad_or_taken_names(fake_repo: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    shutil.copytree(REPO / "bots" / "starter-python", fake_repo.bots_dir / "starter-python")
    assert run(fake_repo, monkeypatch, "new-bot", "Not OK!") == 1
    assert run(fake_repo, monkeypatch, "new-bot", "pebble") == 1


@needs_engine
def test_check_passes_for_a_healthy_bot(
    settings: Settings, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(settings, monkeypatch, "check", "magpie") == 0
    assert "All checks passed" in capsys.readouterr().out


@needs_engine
def test_play_records_a_match(settings: Settings, monkeypatch: pytest.MonkeyPatch) -> None:
    assert run(settings, monkeypatch, "play", "pebble", "drifter", "--turns", "20", "--seed", "2") == 0
    assert len(list(settings.replays_dir.glob("*.json"))) == 1
