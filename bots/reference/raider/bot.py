"""Raider: steals ground instead of claiming fresh snow.

Priorities for each unit, first match wins:
  1. A lone enemy unit within HUNT_RANGE steps: trade 1-for-1 and keep the tile.
  2. The nearest enemy-owned crystal.
  3. The nearest enemy-owned tile.
  4. Any tile we don't own.
"""

from collections import Counter

from frostline_bot import Game, run

HUNT_RANGE = 4


def play(game: Game) -> None:
    enemies_at = Counter(u.pos for u in game.enemy_units)
    enemy_crystals = {c for c in game.crystals if game.owner_at(c) == game.enemy}
    reserved: set[tuple[int, int]] = set()

    for unit in game.my_units:
        route = None
        if enemies_at:
            route = game.path_to(
                unit.pos, lambda p: enemies_at.get(p) == 1 and p not in reserved, max_dist=HUNT_RANGE
            )
        if route is None and enemy_crystals - reserved:
            route = game.path_to(unit.pos, lambda p: p in enemy_crystals and p not in reserved)
        if route is None:
            route = game.path_to(
                unit.pos, lambda p: game.owner_at(p) == game.enemy and p not in reserved, max_dist=12
            )
        if route is None:
            route = game.path_to(unit.pos, lambda p: game.owner_at(p) != game.me and p not in reserved)
        if route is None:
            continue

        direction, goal, _ = route
        reserved.add(goal)
        game.move(unit, direction)

    if game.can_spawn:
        game.spawn()


if __name__ == "__main__":
    run(play, name="raider")
