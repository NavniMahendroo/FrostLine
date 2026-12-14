"""Paths and settings. Everything can be overridden with FROSTLINE_* environment variables."""

from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

EXE_SUFFIX = ".exe" if sys.platform == "win32" else ""


def _env_flag(name: str, default: bool) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    root: Path
    data_dir: Path
    database_url: str
    engine_override: Path | None = None
    upload_override: Path | None = None
    turn_ms: int = 300
    allow_uploads: bool = True
    max_concurrent_matches: int = 2
    max_upload_bytes: int = 2 * 1024 * 1024
    cors_origins: list[str] = field(default_factory=list)

    # Repository layout -------------------------------------------------------
    @property
    def bots_dir(self) -> Path:
        return self.root / "bots"

    @property
    def sdk_dir(self) -> Path:
        return self.root / "bots" / "sdk" / "python"

    @property
    def maps_dir(self) -> Path:
        return self.root / "maps"

    @property
    def assets_dir(self) -> Path:
        return self.root / "assets"

    @property
    def avatars_dir(self) -> Path:
        return self.root / "assets" / "avatars"

    @property
    def upload_dir(self) -> Path:
        """Avatars made in the studio. Served at /assets/avatars/uploads wherever they live."""
        return self.upload_override or self.avatars_dir / "uploads"

    @property
    def web_dir(self) -> Path:
        return self.root / "web"

    @property
    def build_bin_dir(self) -> Path:
        return self.root / "build" / "bin"

    # Runtime data (git-ignored) ----------------------------------------------
    @property
    def replays_dir(self) -> Path:
        return self.data_dir / "replays"

    @property
    def logs_dir(self) -> Path:
        return self.data_dir / "logs"

    @property
    def engine_path(self) -> Path:
        if self.engine_override is not None:
            return self.engine_override
        return self.build_bin_dir / f"frostline-engine{EXE_SUFFIX}"

    def ensure_data_dirs(self) -> None:
        for path in (self.data_dir, self.replays_dir, self.logs_dir, self.upload_dir):
            path.mkdir(parents=True, exist_ok=True)


def load_settings() -> Settings:
    # server/arena/config.py -> parents[2] is the repository root.
    root = Path(os.environ.get("FROSTLINE_ROOT") or Path(__file__).resolve().parents[2])
    data_dir = Path(os.environ.get("FROSTLINE_DATA_DIR") or root / "data")
    database_url = (
        os.environ.get("FROSTLINE_DATABASE_URL") or f"sqlite:///{(data_dir / 'arena.db').as_posix()}"
    )
    engine = os.environ.get("FROSTLINE_ENGINE")
    uploads = os.environ.get("FROSTLINE_UPLOAD_DIR")
    origins = os.environ.get("FROSTLINE_CORS_ORIGINS", "")
    return Settings(
        root=root,
        data_dir=data_dir,
        database_url=database_url,
        engine_override=Path(engine) if engine else None,
        upload_override=Path(uploads) if uploads else None,
        turn_ms=int(os.environ.get("FROSTLINE_TURN_MS", "300")),
        allow_uploads=_env_flag("FROSTLINE_ALLOW_UPLOADS", True),
        max_concurrent_matches=int(os.environ.get("FROSTLINE_MAX_CONCURRENT_MATCHES", "2")),
        cors_origins=[o.strip() for o in origins.split(",") if o.strip()],
    )
