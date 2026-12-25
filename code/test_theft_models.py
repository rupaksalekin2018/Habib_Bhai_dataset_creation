"""Small tests for the theft classes. Run them with: pytest"""

import numpy as np
import polars as pl
import pytest

from common import fill_gaps, is_light, longest_part
from make_dataset import (add_theft, change_classes, choose_classes, choose_splits,
                          has_effect, is_flat, possible_starts, split_years)
from make_full_files import replace_theft_days
from settings import CLASS_WEIGHTS, HOURS, LABELS, RATES, THEFT_DAYS
from theft_models import apply_theft, peak_start
from variants import order_theft_meters, theft_meter_count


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
    classes = choose_classes(2400, 10, rng)
    assert list(np.bincount(classes)) == [2160] + [20] * 12
    splits = choose_splits(classes, rng)
    for theft_class in range(1, 13):
        members = splits[classes == theft_class]
        assert [(members == s).sum() for s in ("train", "validation", "test")] == [14, 3, 3]


def test_gap_uses_the_same_hour_of_the_nearest_week():
    x = np.arange(28 * 24, dtype=np.float32).reshape(28, 24)
    x[10, 5] = np.nan
    assert fill_gaps(x)[10, 5] == x[3, 5]


def test_street_lights_are_found():
    light = np.ones((30, 24), dtype=np.float32)
    light[:, 8:18] = 0
    assert is_light(light)
    assert not is_light(np.ones((30, 24), dtype=np.float32))


def test_record_is_the_longest_part_without_a_long_gap():
    kwh = np.ones((100, 24), dtype=np.float32)
    kwh[0, 3] = np.nan           # the first day is not complete
    kwh[20:27] = np.nan          # a long gap of seven days
    kwh[50:56] = np.nan          # a short gap of six days
    assert longest_part(kwh) == (27, 100)
    assert longest_part(kwh[:50]) == (27, 50)
    assert longest_part(np.full((9, 24), np.nan)) == (0, 0)


def test_last_year_has_the_remaining_days():
    assert split_years(366) == [(0, 366)]
    assert split_years(800) == [(0, 365), (365, 800)]


def test_theft_starts_only_when_the_home_has_regular_use():
    kwh = np.ones((365, 24))
    kwh[100:200] = 0             # the home is empty for 100 days
    starts = possible_starts(kwh, 7)
    assert starts[0] == 30 and starts[-1] == 358
    assert not np.isin(np.arange(94, 227), starts).any()


def test_a_theft_without_effect_is_found():
    true = np.ones((10, 24), dtype=np.float32)
    assert has_effect(true, true * 0.5)
    assert not has_effect(true, true)
    assert not has_effect(true, true * 0.995)        # too little energy
    few_days = true.copy()
    few_days[:4] = 0
    assert not has_effect(true, few_days)            # too few days


def test_homes_with_flat_use_are_found():
    kwh = np.full((365, 24), 0.1, dtype=np.float32)
    assert is_flat(kwh)
    kwh = kwh * np.linspace(1, 2, 365)[:, None]
    kwh[:, 18:22] *= 3
    assert not is_flat(kwh.astype(np.float32))


def test_each_year_has_one_theft_period():
    rng = np.random.default_rng(4)
    days = np.array([400, 1000])
    kwh = np.round(rng.gamma(2, 0.2, size=(1400, 24)), 3).astype(np.float32)
    first_row = np.array([0, 400])
    events = add_theft(kwh, first_row, days, np.array([0, 1]), rng)
    assert [event["row"] for event in events] == [1, 1]
    assert 430 <= events[0]["first_day"] < 765 <= events[1]["first_day"] - 30
    for event in events:
        assert event["days"] in THEFT_DAYS
        assert event["reported"].shape == (event["days"], 24)

    # The other mix keeps the days of the theft, but it has another class.
    other = change_classes(kwh, first_row, events, np.array([0, 9]), rng)
    for old, new in zip(events, other):
        assert (old["first_day"], old["days"]) == (new["first_day"], new["days"])
        assert new["theft_class"] == 9
        assert (new["reported"] != old["reported"]).any()


@pytest.fixture
def selection():
    rng = np.random.default_rng(5)
    classes = choose_classes(2000, 10, rng)
    splits = choose_splits(classes, rng)
    order, order_classes = order_theft_meters(
        classes, splits, np.zeros(2000, dtype=bool), rng)
    return classes, splits, order, order_classes


def test_the_reference_theft_meters_come_first(selection):
    classes, splits, order, order_classes = selection
    first = order[:200]
    assert set(first) == set(np.nonzero(classes)[0])
    assert (order_classes["uniform"][:200] == classes[first]).all()
    assert len(set(order)) == len(order) == 600


@pytest.mark.parametrize("percent", RATES)
@pytest.mark.parametrize("mix", CLASS_WEIGHTS)
def test_each_rate_has_the_correct_classes_and_splits(selection, percent, mix):
    classes, splits, order, order_classes = selection
    count = theft_meter_count(len(classes), percent)
    found = np.bincount(order_classes[mix][:count], minlength=13)[1:]
    target = np.array(CLASS_WEIGHTS[mix]) / sum(CLASS_WEIGHTS[mix]) * count
    assert (found > 0).all()
    assert np.abs(found - target).max() <= 1.001
    if percent != 10:        # the reference variant has its own split of each class
        train = (splits[order[:count]] == "train").sum()
        assert abs(train - 0.70 * count) < 2


def test_theft_days_replace_the_true_days():
    true = pl.DataFrame({"meter_id": ["a", "a", "b"], "date": ["1", "2", "1"],
                         **{hour: [1.0, 2.0, 3.0] for hour in HOURS},
                         "hours_filled": [0, 0, 0]},
                        schema_overrides={"hours_filled": pl.UInt8})
    theft = true[1:2].with_columns(
        [pl.lit(0.5).alias(hour) for hour in HOURS]
        + [pl.lit(1, pl.UInt8).alias("theft"), pl.lit(4, pl.UInt8).alias("theft_class")]
        + [pl.lit(1, pl.UInt8).alias(label) for label in LABELS])
    table = replace_theft_days(true, theft)
    assert table["h00"].to_list() == [1.0, 0.5, 3.0]
    assert table["theft_class"].to_list() == [0, 4, 0]
    assert table["y23"].to_list() == [0, 1, 0]
