import pytest

from arena.ratings import elo_update, expected_score


def test_equal_ratings_expect_half() -> None:
    assert expected_score(1000, 1000) == pytest.approx(0.5)


def test_expectations_are_complementary() -> None:
    assert expected_score(1200, 1000) + expected_score(1000, 1200) == pytest.approx(1.0)


def test_updates_are_zero_sum() -> None:
    a, b = elo_update(1100, 950, winner=1)
    assert a + b == pytest.approx(2050)


def test_draw_between_equals_changes_nothing() -> None:
    assert elo_update(1000, 1000, winner=None) == pytest.approx((1000, 1000))


def test_upsets_move_ratings_more_than_expected_wins() -> None:
    favourite_wins, _ = elo_update(1200, 1000, winner=0)
    underdog_wins, _ = elo_update(1000, 1200, winner=0)
    assert underdog_wins - 1000 > favourite_wins - 1200 > 0
