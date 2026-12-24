"""Functions that all three datasets use."""

import hashlib
from datetime import date, timedelta

import numpy as np
import polars as pl

from settings import (LONG_GAP, MIN_ACTIVE_DAY_SHARE, MIN_DAY_KWH, MIN_DAYS,
                      MIN_MEASURED_SHARE, PERIODS, WORK)


def longest_part(kwh):
    """Return the first day and the end of the longest part without a long gap.

    kwh has the shape (days, 24). The part starts and stops with a complete day.
    """
    complete = np.nonzero(~np.isnan(kwh).any(axis=1))[0]
    if len(complete) == 0:
        return 0, 0
    breaks = np.nonzero(np.diff(complete) > LONG_GAP)[0] + 1
    parts = np.split(complete, breaks)
    longest = max(parts, key=lambda part: part[-1] - part[0])
    return int(longest[0]), int(longest[-1]) + 1


def fill_gaps(kwh):
    """Fill empty hours with the same hour and weekday of the nearest week."""
    filled = kwh.copy()
    days = len(kwh)
    for weeks in range(1, days // 7 + 1):
        for shift in (7 * weeks, -7 * weeks):
            day, hour = np.nonzero(np.isnan(filled))
            if len(day) == 0:
                return filled
            source_day = day - shift
            inside = (source_day >= 0) & (source_day < days)
            filled[day[inside], hour[inside]] = kwh[source_day[inside], hour[inside]]
    return filled


def is_light(kwh):
    """Find street lights: no use from 11:00 to 15:00 on most days."""
    return (kwh[:, 11:15] == 0).all(axis=1).mean() > 0.9


def clean_and_save(name, blocks, meters, remove_lights=False):
    """Select the good meters, fill the small gaps and save the result.

    blocks gives arrays with the shape (meters, days, 24). An empty hour is NaN.
    meters is a table with one row for each meter, in the same order.
    remove_lights must be False if the homes have solar panels, because such
    homes can also have no use from the grid during the day.

    The meters have records with different lengths. The file kwh.bin has one
    row of 24 hours for each day: all days of the first meter, then the next.
    """
    folder = WORK / name
    folder.mkdir(parents=True, exist_ok=True)
    steps = ["homes in the source", "one year or more without a long gap",
             "enough measured hours", "regular use"]
    if remove_lights:
        steps.append("not a street light")
    steps.append("no copy (final)")
    count_meters = dict.fromkeys(steps, 0)
    count_days = dict.fromkeys(steps, 0)

    def count(step, days):
        count_meters[step] += 1
        count_days[step] += int(days)

    seen = set()
    keep, gap_counts = [], []
    number = -1
    with open(folder / "kwh.bin", "wb") as file:
        for block in blocks:
            for kwh in block:
                number += 1
                if np.isnan(kwh).all():
                    continue
                count(steps[0], (~np.isnan(kwh)).any(axis=1).sum())
                first, end = longest_part(kwh)
                if end - first < MIN_DAYS:
                    continue
                count(steps[1], end - first)
                kwh = kwh[first:end]
                gaps = np.isnan(kwh)
                if gaps.mean() > 1 - MIN_MEASURED_SHARE:
                    continue
                count(steps[2], end - first)
                kwh = np.round(fill_gaps(kwh), 3)
                active_days = kwh.sum(axis=1) >= MIN_DAY_KWH
                if active_days.mean() < MIN_ACTIVE_DAY_SHARE:
                    continue
                count(steps[3], end - first)
                if remove_lights:
                    if is_light(kwh):
                        continue
                    count("not a street light", end - first)

                # The same home can be in the source two times. Keep the first.
                code = hashlib.md5(kwh.tobytes()).digest()
                if code in seen:
                    continue
                seen.add(code)
                count(steps[-1], end - first)
                kwh.astype(np.float32).tofile(file)
                gap_counts.append(gaps.sum(axis=1).astype(np.uint8))
                keep.append((number, first, end - first))

    np.save(folder / "hours_filled.npy", np.concatenate(gap_counts))
    first_day = date.fromisoformat(PERIODS[name][0])
    rows = [row for row, first, days in keep]
    meters[rows].with_columns(
        pl.Series("start_date", [first_day + timedelta(days=first)
                                 for row, first, days in keep]),
        pl.Series("days", [days for row, first, days in keep]),
    ).write_csv(folder / "meters.csv")
    selection = pl.DataFrame({
        "step": steps, "meters": list(count_meters.values()),
        "meter_days": list(count_days.values())})
    selection.write_csv(folder / "selection.csv")
    print(selection)


def load_clean(name):
    """Return the clean readings (all days, 24), the gap counts and the meters."""
    folder = WORK / name
    kwh = np.memmap(folder / "kwh.bin", dtype=np.float32, mode="r").reshape(-1, 24)
    return (kwh, np.load(folder / "hours_filled.npy"),
            pl.read_csv(folder / "meters.csv", try_parse_dates=True))


def take_days(array, rows):
    """Read the selected days. One long read is faster than many short reads."""
    first = rows[0]
    return np.array(array[first:rows[-1] + 1])[rows - first]


def list_days(meters):
    """Return the meter row and the date of each day in the clean readings."""
    days = meters["days"].to_numpy()
    first_row = np.cumsum(days) - days
    row = np.repeat(np.arange(len(days)), days)
    place = np.arange(days.sum()) - first_row[row]
    start = meters["start_date"].to_numpy().astype("datetime64[D]")
    return first_row, row, start[row] + place
