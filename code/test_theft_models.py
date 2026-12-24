"""Small tests for the theft classes. Run them with: pytest"""

import numpy as np
import pytest

from common import fill_gaps, first_copies, is_light
from make_dataset import choose_classes, choose_splits
from theft_models import apply_theft, peak_start


@pytest.fixture
def days():
    rng = np.random.default_rng(1)
    x = rng.gamma(2, 0.2, size=(40, 24))
    x[:, 18:22] += 1
    return np.round(x, 3)


def run(days, theft_class):
    rng = np.random.default_rng(2)
    low_day = days[days.sum(axis=1).argmin()] * 0.9
    return apply_theft(days, theft_class, 0.5, peak_start(days), low_day, rng)


@pytest.mark.parametrize("theft_class", range(1, 13))
def test_readings_are_possible(days, theft_class):
    y = run(days, theft_class)
    assert y.shape == days.shape
    assert (y >= 0).all()
    assert (y != days).any(axis=1).all()


@pytest.mark.parametrize("theft_class", [1, 2, 3, 4, 5, 6, 7, 8, 12])
def test_these_classes_lower_the_daily_energy(days, theft_class):
    assert (run(days, theft_class).sum(axis=1) < days.sum(axis=1)).all()


@pytest.mark.parametrize("theft_class", [9, 10, 11])
def test_these_classes_keep_the_daily_energy(days, theft_class):
    change = run(days, theft_class).sum(axis=1) - days.sum(axis=1)
    assert np.abs(change).max() < 0.0125


def test_window_classes_change_only_the_window(days):
    for theft_class in (2, 4):
        changed = (run(days, theft_class) != days).any(axis=0)
        assert list(np.nonzero(changed)[0]) == [18, 19, 20, 21]


def test_replay_never_reports_more_than_the_true_day(days):
    old_day = days[0]
    y = apply_theft(days, 12, 0.5, 18, old_day, None)
    assert (y.sum(axis=1) <= days.sum(axis=1) + 1e-9).all()


def test_class_counts_and_splits():
    rng = np.random.default_rng(3)
    classes = choose_classes(2400, 0.10, "uniform", rng)
    assert list(np.bincount(classes)) == [2160] + [20] * 12
    splits = choose_splits(classes, rng)
    for theft_class in range(1, 13):
        members = splits[classes == theft_class]
        assert [(members == s).sum() for s in ("train", "validation", "test")] == [14, 3, 3]


def test_gap_uses_the_same_hour_of_the_nearest_week():
    x = np.arange(28 * 24, dtype=np.float32).reshape(1, 28, 24)
    x[0, 10, 5] = np.nan
    assert fill_gaps(x)[0, 10, 5] == x[0, 3, 5]


def test_copies_of_a_meter_are_found():
    block = np.arange(3 * 7 * 24, dtype=np.float32).reshape(3, 7, 24)
    block[2] = block[0]
    seen = set()
    assert list(first_copies(block, seen)) == [True, True, False]
    assert not first_copies(block, seen).any()


def test_street_lights_are_found():
    block = np.ones((2, 30, 24), dtype=np.float32)
    block[1, :, 8:18] = 0
    assert list(is_light(block)) == [False, True]
