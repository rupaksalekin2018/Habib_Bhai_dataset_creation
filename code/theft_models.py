"""The 12 theft classes.

Each function gets the true readings and returns the readings that the
utility receives. The array x has one row for each day and 24 columns (kWh).
"""

import numpy as np

from settings import FACTOR, PEAK_HOURS

CLASS_NAMES = {
    0: "normal",
    1: "constant reduction",
    2: "zero reading in the peak window",
    3: "random reduction each hour",
    4: "reduction in the peak window",
    5: "random share of the daily mean",
    6: "upper limit",
    7: "constant subtraction",
    8: "growing reduction in the day",
    9: "daily mean",
    10: "reversed day",
    11: "peak energy moved to other hours",
    12: "replay of a low day",
}


def constant_reduction(x, factor):
    return x * factor


def zero_in_window(x, start):
    y = x.copy()
    y[:, start:start + PEAK_HOURS] = 0
    return y


def random_reduction(x, rng):
    return x * rng.uniform(*FACTOR, size=x.shape)


def reduction_in_window(x, factor, start):
    y = x.copy()
    y[:, start:start + PEAK_HOURS] *= factor
    return y


def random_share_of_mean(x, rng):
    return x.mean(axis=1, keepdims=True) * rng.uniform(*FACTOR, size=x.shape)


def upper_limit(x, factor):
    return np.minimum(x, factor * x.max(axis=1, keepdims=True))


def constant_subtraction(x, factor):
    return np.maximum(x - factor * x.mean(axis=1, keepdims=True), 0)


def growing_reduction(x, factor):
    return x * np.linspace(1, factor, 24)


def daily_mean(x):
    return np.repeat(x.mean(axis=1, keepdims=True), 24, axis=1)


def reversed_day(x):
    return x[:, ::-1].copy()


def move_peak(x, factor, start):
    y = reduction_in_window(x, factor, start)
    moved = (x - y).sum(axis=1, keepdims=True)
    other_hours = np.ones(24, dtype=bool)
    other_hours[start:start + PEAK_HOURS] = False
    y[:, other_hours] += moved / (24 - PEAK_HOURS)
    return y


def replay(x, old_day):
    """Send an old low day again. Keep the true day if it is lower."""
    lower = x.sum(axis=1) <= old_day.sum()
    y = np.tile(old_day, (len(x), 1))
    y[lower] = x[lower]
    return y


def peak_start(x):
    """Return the first hour of the window with the highest mean use."""
    profile = x.mean(axis=0)
    windows = [profile[hour:hour + PEAK_HOURS].sum()
               for hour in range(24 - PEAK_HOURS + 1)]
    return int(np.argmax(windows))


def apply_theft(x, theft_class, factor, start, old_day, rng):
    """Apply one theft class and round to 1 Wh."""
    x = x.astype(np.float64)
    if theft_class == 1:
        y = constant_reduction(x, factor)
    elif theft_class == 2:
        y = zero_in_window(x, start)
    elif theft_class == 3:
        y = random_reduction(x, rng)
    elif theft_class == 4:
        y = reduction_in_window(x, factor, start)
    elif theft_class == 5:
        y = random_share_of_mean(x, rng)
    elif theft_class == 6:
        y = upper_limit(x, factor)
    elif theft_class == 7:
        y = constant_subtraction(x, factor)
    elif theft_class == 8:
        y = growing_reduction(x, factor)
    elif theft_class == 9:
        y = daily_mean(x)
    elif theft_class == 10:
        y = reversed_day(x)
    elif theft_class == 11:
        y = move_peak(x, factor, start)
    elif theft_class == 12:
        y = replay(x, old_day.astype(np.float64))
    else:
        raise ValueError(f"Unknown theft class: {theft_class}")
    return np.round(y, 3)
