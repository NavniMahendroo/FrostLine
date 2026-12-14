"""Magpie: collects crystals and guards them.

- A unit standing on one of our crystals stays there as its guard
  (one guard per crystal), so a lone raider trades itself away.
- Other units go for the nearest crystal we don't own, then plain ground.
"""

from frostline_bot import Game, run


def play(game: Game) -> None:
    guarded: set[tuple[int, int]] = set()
    reserved: set[tuple[int, int]] = set()

    for unit in game.my_units:
        here = unit.pos
        if game.tile(here) == "*" and game.owner_at(here) == game.me and here not in guarded:
            guarded.add(here)
            continue  # guard duty: stay

        open_crystals = {c for c in game.crystals if game.owner_at(c) != game.me and c not in reserved}
        route = None
        if open_crystals:
            route = game.path_to(here, open_crystals.__contains__)
        if route is None:
            route = game.path_to(here, lambda p: game.owner_at(p) != game.me and p not in reserved)
        if route is None:
            continue

        direction, goal, _ = route
        reserved.add(goal)
        game.move(unit, direction)

    if game.can_spawn:
        game.spawn()


if __name__ == "__main__":
    run(play, name="magpie")
