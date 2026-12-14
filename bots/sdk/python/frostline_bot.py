"""Tiny helper library for writing Frostline bots in Python.

A bot is a function that receives a `Game` each turn and gives orders:

    from frostline_bot import Game, run

    def play(game: Game) -> None:
        for unit in game.my_units:
            game.move(unit, "N")
        if game.can_spawn:
            game.spawn()

    run(play, name="my-bot")

`run` handles the protocol (one JSON line in, one JSON line out, flush), so
your bot only has to think. The arena puts this folder on PYTHONPATH when it
starts Python bots. Standard library only, so any Python 3.10+ works.
"""

from __future__ import annotations

import json
import sys
import traceback
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass

Pos = tuple[int, int]

DIRECTIONS: dict[str, Pos] = {"N": (0, -1), "E": (1, 0), "S": (0, 1), "W": (-1, 0)}
WALLS = frozenset("#T")


@dataclass(frozen=True)
class Unit:
    id: int
    owner: int
    x: int
    y: int

    @property
    def pos(self) -> Pos:
        return (self.x, self.y)


class Game:
    """What a bot knows about the match. Map data is fixed; the rest refreshes each turn."""

    def __init__(self, init: dict) -> None:
        self.me: int = init["you"]
        self.enemy: int = 1 - self.me
        self.seed: int = init["seed"]
        self.width: int = init["width"]
        self.height: int = init["height"]
        self.rows: list[str] = init["rows"]
        self.max_turns: int = init["max_turns"]
        self.spawn_cost: int = init["spawn_cost"]
        self.max_units: int = init["max_units"]
        self.my_base: Pos = tuple(init["bases"][self.me])  # type: ignore[assignment]
        self.enemy_base: Pos = tuple(init["bases"][self.enemy])  # type: ignore[assignment]
        self.crystals: list[Pos] = [
            (x, y) for y, row in enumerate(self.rows) for x, c in enumerate(row) if c == "*"
        ]
        # The map never changes, so safe neighbours are computed once (BFS is the hot loop).
        self._adjacent: dict[Pos, list[tuple[str, Pos]]] = {
            (x, y): self._safe_steps((x, y)) for y in range(self.height) for x in range(self.width)
        }

        self.turn = 0
        self.units: list[Unit] = []
        self.energy = [0, 0]
        self.scores = [0, 0]
        self._owners: list[str] = []
        self._orders: dict[int, str] = {}
        self._spawn = False

    # -- per-turn state -------------------------------------------------------

    def begin_turn(self, msg: dict) -> None:
        self.turn = msg["turn"]
        self.units = [Unit(u["id"], u["owner"], u["x"], u["y"]) for u in msg["units"]]
        self.energy = msg["energy"]
        self.scores = msg["scores"]
        self._owners = msg["owners"]
        self._orders = {}
        self._spawn = False

    @property
    def my_units(self) -> list[Unit]:
        return [u for u in self.units if u.owner == self.me]

    @property
    def enemy_units(self) -> list[Unit]:
        return [u for u in self.units if u.owner == self.enemy]

    @property
    def my_energy(self) -> int:
        return self.energy[self.me]

    @property
    def can_spawn(self) -> bool:
        return self.my_energy >= self.spawn_cost and len(self.my_units) < self.max_units

    # -- map queries ------------------------------------------------------------

    def tile(self, pos: Pos) -> str:
        x, y = pos
        return self.rows[y][x]

    def in_bounds(self, pos: Pos) -> bool:
        x, y = pos
        return 0 <= x < self.width and 0 <= y < self.height

    def is_safe(self, pos: Pos) -> bool:
        """Walkable and not the enemy base (stepping there destroys the unit)."""
        return self.in_bounds(pos) and self.tile(pos) not in WALLS and pos != self.enemy_base

    def owner_at(self, pos: Pos) -> int | None:
        """0 or 1 for the owning player, None if nobody owns the tile."""
        x, y = pos
        c = self._owners[y][x]
        return None if c == "." else int(c)

    def neighbors(self, pos: Pos) -> list[tuple[str, Pos]]:
        """Safe (direction, position) pairs one step away."""
        return self._adjacent[pos]

    def path_to(
        self, start: Pos, is_goal: Callable[[Pos], bool], max_dist: int | None = None
    ) -> tuple[str, Pos, int] | None:
        """Breadth-first search for the nearest safe tile where is_goal(pos) is true.

        Returns (first step direction, goal position, distance), or None when no
        goal is reachable within max_dist steps. The start tile never counts as a goal.
        """
        seen = {start}
        queue: deque[tuple[Pos, str, int]] = deque([(start, "STAY", 0)])
        while queue:
            pos, first, dist = queue.popleft()
            if dist > 0 and is_goal(pos):
                return first, pos, dist
            if max_dist is not None and dist >= max_dist:
                continue
            for name, nxt in self._adjacent[pos]:
                if nxt not in seen:
                    seen.add(nxt)
                    queue.append((nxt, name if dist == 0 else first, dist + 1))
        return None

    def _safe_steps(self, pos: Pos) -> list[tuple[str, Pos]]:
        x, y = pos
        steps = ((name, (x + dx, y + dy)) for name, (dx, dy) in DIRECTIONS.items())
        return [(name, nxt) for name, nxt in steps if self.is_safe(nxt)]

    # -- orders -----------------------------------------------------------------

    def move(self, unit: Unit, direction: str) -> None:
        if direction not in DIRECTIONS and direction != "STAY":
            raise ValueError(f"unknown direction {direction!r}; use N, E, S, W or STAY")
        self._orders[unit.id] = direction

    def spawn(self) -> None:
        self._spawn = True

    def reply(self) -> dict:
        orders = [{"unit": uid, "move": move} for uid, move in self._orders.items()]
        return {"turn": self.turn, "orders": orders, "spawn": self._spawn}


def log(*parts: object) -> None:
    """Print debugging output. Never use print() for this: stdout is the protocol channel."""
    print(*parts, file=sys.stderr, flush=True)


def _send(message: dict) -> None:
    sys.stdout.write(json.dumps(message, separators=(",", ":")) + "\n")
    sys.stdout.flush()


def run(play: Callable[[Game], None], name: str) -> None:
    """Runs the protocol loop until the match ends or stdin closes."""
    game: Game | None = None
    while line := sys.stdin.readline():
        msg = json.loads(line)
        kind = msg.get("type")
        if kind == "init":
            game = Game(msg)
            _send({"type": "ready", "name": name})
        elif kind == "turn" and game is not None:
            game.begin_turn(msg)
            try:
                play(game)
            except Exception:  # a bug in one turn should not forfeit the match
                traceback.print_exc(file=sys.stderr)
            _send(game.reply())
        elif kind == "end":
            break
