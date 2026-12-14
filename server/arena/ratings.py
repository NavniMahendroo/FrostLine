"""Elo ratings. Small and pure so alternative systems (TrueSkill, Glicko) can sit beside it."""

from __future__ import annotations

START_RATING = 1000.0
K_FACTOR = 32.0


def expected_score(rating: float, opponent: float) -> float:
    """Probability-like expectation that `rating` beats `opponent`."""
    return 1.0 / (1.0 + 10 ** ((opponent - rating) / 400.0))


def elo_update(
    rating_a: float, rating_b: float, winner: int | None, k: float = K_FACTOR
) -> tuple[float, float]:
    """New ratings after one game. winner is 0 (A won), 1 (B won) or None (draw)."""
    score_a = 0.5 if winner is None else (1.0 if winner == 0 else 0.0)
    delta = k * (score_a - expected_score(rating_a, rating_b))
    return rating_a + delta, rating_b - delta
