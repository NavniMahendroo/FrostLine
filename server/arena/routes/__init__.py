"""HTTP routes, grouped by resource. Each module exposes a `router`."""

from fastapi import Request

from arena.services import Arena


def get_arena(request: Request) -> Arena:
    """FastAPI dependency: the Arena instance created in app.create_app()."""
    arena: Arena = request.app.state.arena
    return arena
