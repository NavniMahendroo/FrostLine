"""Drifter: wanders at random. The baseline every other bot should beat.

It also checks that the arena handles a bot whose moves look like noise.
Randomness is seeded from the match seed, so replays are reproducible.
"""

import random

from frostline_bot import Game, run

rng: random.Random | None = None


def play(game: Game) -> None:
    global rng
    if rng is None:
        rng = random.Random(game.seed * 2 + game.me)

    for unit in game.my_units:
        options = [direction for direction, _ in game.neighbors(unit.pos)]
        if options:
            game.move(unit, rng.choice(options))

    if game.can_spawn and rng.random() < 0.5:
        game.spawn()


if __name__ == "__main__":
    run(play, name="drifter")
