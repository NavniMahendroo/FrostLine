"""Shared fixtures. Tests use the real bots and maps, but write data to a temp folder."""

from __future__ import annotations

from pathlib import Path

import pytest

from arena.config import Settings, load_settings

REPO = Path(__file__).resolve().parents[2]
ENGINE = load_settings().engine_path  # honours FROSTLINE_ENGINE

needs_engine = pytest.mark.skipif(not ENGINE.is_file(), reason="engine not built: run `arena build`")


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    data = tmp_path / "data"
    return Settings(
        root=REPO,
        data_dir=data,
        database_url=f"sqlite:///{(data / 'arena.db').as_posix()}",
        engine_override=ENGINE,
        upload_override=tmp_path / "uploads",
        turn_ms=1000,  # generous: CI machines can be slow, and timeouts would make tests flaky
    )


@pytest.fixture
def fake_repo(tmp_path: Path) -> Settings:
    """An empty repository layout for tests that need to create broken bots or maps."""
    root = tmp_path / "repo"
    for folder in ("bots/community", "maps", "assets/avatars/builtin", "web"):
        (root / folder).mkdir(parents=True)
    data = tmp_path / "data"
    return Settings(root=root, data_dir=data, database_url=f"sqlite:///{(data / 'arena.db').as_posix()}")
