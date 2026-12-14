"""Pebble: the Python starter bot. Copy this folder to start your own.

Strategy, in three lines:
  1. Each unit heads for the nearest tile we don't own yet.
  2. Units reserve their target, so two units never chase the same tile.
  3. Spawn a new unit whenever we can afford one.

Run it in a match:   arena play pebble drifter
"""

from frostline_bot import Game, run

CRYSTAL_DETOUR = 5  # take a crystal over plain snow if it is at most this many steps away


def play(game: Game) -> None:
    reserved: set[tuple[int, int]] = set()

    def unclaimed(pos: tuple[int, int]) -> bool:
        return game.owner_at(pos) != game.me and pos not in reserved

    def unclaimed_crystal(pos: tuple[int, int]) -> bool:
        return game.tile(pos) == "*" and unclaimed(pos)

    for unit in game.my_units:
        route = game.path_to(unit.pos, unclaimed_crystal, max_dist=CRYSTAL_DETOUR)
        if route is None:
            route = game.path_to(unit.pos, unclaimed)
        if route is None:
            continue  # nothing left to claim: this unit stays put

        direction, goal, _distance = route
        reserved.add(goal)
        game.move(unit, direction)

    if game.can_spawn:
        game.spawn()


if __name__ == "__main__":
    run(play, name="pebble")
