"""Matches, replays and the leaderboard."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from arena.routes import get_arena
from arena.schemas import BotOut, MatchCreate, MatchOut
from arena.services import Arena, ArenaError

router = APIRouter()
ArenaDep = Annotated[Arena, Depends(get_arena)]


@router.post("/matches", response_model=MatchOut, status_code=201)
def create_match(body: MatchCreate, arena: ArenaDep) -> MatchOut:
    """Plays a match right away (a few seconds) and returns the result with its replay URL.

    A plain `def` endpoint: FastAPI runs it in a worker thread, so the server
    stays responsive while the engine plays.
    """
    try:
        record = arena.play(
            body.bot_a,
            body.bot_b,
            body.map,
            seed=body.seed,
            avatar_a=body.avatar_a,
            avatar_b=body.avatar_b,
            rated=body.rated,
            wait=False,
        )
    except ArenaError as exc:
        raise HTTPException(422, str(exc)) from exc
    return MatchOut.from_record(record)


@router.get("/matches", response_model=list[MatchOut])
def list_matches(
    arena: ArenaDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    bot: str | None = None,
) -> list[MatchOut]:
    return [MatchOut.from_record(r) for r in arena.recent_matches(limit, bot)]


@router.get("/matches/{match_id}", response_model=MatchOut)
def get_match(match_id: str, arena: ArenaDep) -> MatchOut:
    try:
        return MatchOut.from_record(arena.get_match(match_id))
    except ArenaError as exc:
        raise HTTPException(404, str(exc)) from exc


@router.get("/matches/{match_id}/replay", response_class=FileResponse)
def get_replay(match_id: str, arena: ArenaDep) -> FileResponse:
    if not match_id.isalnum():  # ids are uuid hex; never let a path through
        raise HTTPException(404, "unknown match")
    path = arena.settings.replays_dir / f"{match_id}.json"
    if not path.is_file():
        raise HTTPException(404, "replay not found")
    return FileResponse(path, media_type="application/json")


@router.get("/leaderboard", response_model=list[BotOut])
def leaderboard(arena: ArenaDep) -> list[BotOut]:
    return [BotOut.from_standing(s) for s in arena.leaderboard()]
