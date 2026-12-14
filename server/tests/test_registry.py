from pathlib import Path

import pytest

from arena.config import Settings
from arena.registry import ManifestError, discover_avatars, discover_bots, discover_maps, load_bot


def write_bot(settings: Settings, folder: str, manifest: str, files: dict[str, str] | None = None) -> Path:
    path = settings.bots_dir / "community" / folder
    path.mkdir(parents=True)
    (path / "bot.toml").write_text(manifest, encoding="utf-8")
    for name, text in (files or {"bot.py": "print('hi')"}).items():
        (path / name).write_text(text, encoding="utf-8")
    return path


def test_repository_bots_are_discovered(settings: Settings) -> None:
    bots, problems = discover_bots(settings)
    assert problems == []
    assert {"pebble", "ironclad", "drifter", "magpie", "raider"} <= set(bots)
    assert bots["pebble"].category == "starter"
    assert bots["magpie"].category == "reference"
    assert bots["pebble"].command[-1].endswith("bot.py")


def test_repository_maps_and_avatars_are_discovered(settings: Settings) -> None:
    maps = discover_maps(settings)
    assert {"first-snow", "glacier-pass", "pine-hollow"} <= set(maps)
    assert maps["first-snow"].width == 16
    avatars = discover_avatars(settings)
    assert "builtin/frost-fox" in avatars
    assert avatars["builtin/frost-fox"].url == "/assets/avatars/builtin/frost-fox.png"


def test_every_bot_uses_a_known_avatar(settings: Settings) -> None:
    avatars = discover_avatars(settings)
    for bot in discover_bots(settings)[0].values():
        assert bot.avatar in avatars, f"{bot.name} uses unknown avatar {bot.avatar}"


def test_minimal_manifest_gets_defaults(fake_repo: Settings) -> None:
    folder = write_bot(fake_repo, "tiny", 'name = "tiny"\nlanguage = "python"\n')
    bot = load_bot(folder, fake_repo)
    assert bot.display_name == "Tiny"
    assert bot.author == "unknown"
    assert bot.category == "community"


@pytest.mark.parametrize(
    ("manifest", "message"),
    [
        ('name = "Bad Name"\nlanguage = "python"\n', '"name" must be'),
        ('name = "ok"\nlanguage = "cobol"\n', '"language" must be one of'),
        ('name = "ok"\nlanguage = "python"\nentry = "missing.py"\n', "entry file not found"),
        ('name = "ok"\nlanguage = "custom"\n', 'custom bots need "command"'),
        ('name = "ok"\nlanguage = "python"\ndescription = "' + "x" * 201 + '"\n', "at most 200"),
        ("this is not toml", "cannot read bot.toml"),
    ],
)
def test_bad_manifests_explain_the_problem(fake_repo: Settings, manifest: str, message: str) -> None:
    folder = write_bot(fake_repo, "broken", manifest)
    with pytest.raises(ManifestError, match=message):
        load_bot(folder, fake_repo)


def test_unbuilt_cpp_bot_is_listed_but_unavailable(fake_repo: Settings) -> None:
    folder = write_bot(
        fake_repo, "fast", 'name = "fast"\nlanguage = "cpp"\nbinary = "fast"\n', {"bot.cpp": ""}
    )
    bot = load_bot(folder, fake_repo)
    assert not bot.available
    assert "arena build" in (bot.unavailable_reason or "")


def test_duplicate_names_are_reported(fake_repo: Settings) -> None:
    write_bot(fake_repo, "one", 'name = "twin"\nlanguage = "python"\n')
    write_bot(fake_repo, "two", 'name = "twin"\nlanguage = "python"\n')
    bots, problems = discover_bots(fake_repo)
    assert list(bots) == ["twin"]
    assert any("already used" in p for p in problems)
