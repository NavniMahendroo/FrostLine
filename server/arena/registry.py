"""Discovers bots, maps and avatars from the repository folders.

Nothing here is cached in a database: the folders are the source of truth, so
adding a bot is just adding a folder with a bot.toml (see docs/WRITING_A_BOT.md).
"""

from __future__ import annotations

import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from arena.config import EXE_SUFFIX, Settings

BOT_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{1,31}$")
LANGUAGES = {"python", "cpp", "custom"}
AVATAR_KINDS = ("builtin", "community", "uploads")
DEFAULT_AVATAR = "builtin/penguin"
MAX_DESCRIPTION = 200


class ManifestError(ValueError):
    """A bot.toml that cannot be used. The message is written for the bot's author."""


@dataclass(frozen=True)
class BotInfo:
    name: str
    display_name: str
    author: str
    language: str
    description: str
    avatar: str
    folder: Path
    category: str  # starter, reference or community
    command: list[str] = field(default_factory=list)
    unavailable_reason: str | None = None  # e.g. a C++ bot that has not been built yet

    @property
    def available(self) -> bool:
        return self.unavailable_reason is None


@dataclass(frozen=True)
class MapInfo:
    slug: str
    name: str
    author: str
    description: str
    width: int
    height: int
    rows: list[str]
    path: Path


@dataclass(frozen=True)
class AvatarInfo:
    id: str  # "<kind>/<file stem>", e.g. "builtin/frost-fox"
    name: str
    kind: str
    path: Path

    @property
    def url(self) -> str:
        return f"/assets/avatars/{self.id}.png"


def _category(folder: Path, bots_dir: Path) -> str:
    top = folder.relative_to(bots_dir).parts[0]
    if top.startswith("starter"):
        return "starter"
    return "reference" if top == "reference" else "community"


def _require_str(data: dict[str, object], key: str, default: str | None = None) -> str:
    value = data.get(key, default)
    if not isinstance(value, str) or not value.strip():
        raise ManifestError(f'"{key}" must be a non-empty string')
    return value.strip()


def load_bot(folder: Path, settings: Settings) -> BotInfo:
    """Reads and validates one bot folder. Raises ManifestError with a fixable message."""
    manifest = folder / "bot.toml"
    try:
        data = tomllib.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError) as exc:
        raise ManifestError(f"cannot read bot.toml: {exc}") from exc

    name = _require_str(data, "name")
    if not BOT_NAME.match(name):
        raise ManifestError(
            '"name" must be 2-32 characters of a-z, 0-9, "-" or "_", starting with a letter or digit'
        )
    language = _require_str(data, "language")
    if language not in LANGUAGES:
        raise ManifestError(f'"language" must be one of {sorted(LANGUAGES)}')
    description = data.get("description", "")
    if not isinstance(description, str):
        raise ManifestError('"description" must be a string')
    description = description.strip()
    if len(description) > MAX_DESCRIPTION:
        raise ManifestError(f'"description" must be at most {MAX_DESCRIPTION} characters')

    command: list[str] = []
    unavailable: str | None = None
    if language == "python":
        entry = folder / _require_str(data, "entry", default="bot.py")
        if not entry.is_file():
            raise ManifestError(f"entry file not found: {entry.name}")
        command = [sys.executable, "-u", str(entry)]
    elif language == "cpp":
        binary = settings.build_bin_dir / f"{_require_str(data, 'binary')}{EXE_SUFFIX}"
        command = [str(binary)]
        if not binary.is_file():
            unavailable = f"not built yet: run `arena build` (expected {binary.name} in build/bin)"
    else:
        raw = data.get("command")
        if not isinstance(raw, list) or not raw or not all(isinstance(p, str) for p in raw):
            raise ManifestError('custom bots need "command", a list of strings such as ["node", "bot.js"]')
        command = list(raw)

    return BotInfo(
        name=name,
        display_name=_require_str(data, "display_name", default=name.title()),
        author=_require_str(data, "author", default="unknown"),
        language=language,
        description=description,
        avatar=_require_str(data, "avatar", default=DEFAULT_AVATAR),
        folder=folder,
        category=_category(folder, settings.bots_dir),
        command=command,
        unavailable_reason=unavailable,
    )


def discover_bots(settings: Settings) -> tuple[dict[str, BotInfo], list[str]]:
    """All bots under bots/, keyed by name, plus human-readable problems found along the way."""
    bots: dict[str, BotInfo] = {}
    problems: list[str] = []
    for manifest in sorted(settings.bots_dir.rglob("bot.toml")):
        folder = manifest.parent
        rel = folder.relative_to(settings.root).as_posix()
        try:
            bot = load_bot(folder, settings)
        except ManifestError as exc:
            problems.append(f"{rel}: {exc}")
            continue
        if bot.name in bots:
            problems.append(f"{rel}: name {bot.name!r} is already used by {bots[bot.name].folder.name}")
            continue
        bots[bot.name] = bot
    return bots, problems


def discover_maps(settings: Settings) -> dict[str, MapInfo]:
    """Maps keyed by file stem. Full validation is the engine's job (`arena check --maps`)."""
    maps: dict[str, MapInfo] = {}
    for path in sorted(settings.maps_dir.glob("*.json")):
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
            rows = [str(r) for r in doc["rows"]]
            maps[path.stem] = MapInfo(
                slug=path.stem,
                name=str(doc["name"]),
                author=str(doc.get("author", "unknown")),
                description=str(doc.get("description", "")),
                width=len(rows[0]),
                height=len(rows),
                rows=rows,
                path=path,
            )
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            continue  # broken maps are reported by `arena check --maps`, not here
    return maps


def discover_avatars(settings: Settings) -> dict[str, AvatarInfo]:
    avatars: dict[str, AvatarInfo] = {}
    for kind in AVATAR_KINDS:
        folder = settings.upload_dir if kind == "uploads" else settings.avatars_dir / kind
        for path in sorted(folder.glob("*.png")):
            avatar_id = f"{kind}/{path.stem}"
            name = path.stem.rsplit("-", 1)[0] if kind == "uploads" else path.stem
            avatars[avatar_id] = AvatarInfo(avatar_id, name.replace("-", " ").title(), kind, path)
    return avatars
