"""Add theft to the clean hourly readings and write the CSV files.

Example:  python make_dataset.py fluvius
"""

import argparse
import shutil
from pathlib import Path

import numpy as np
import polars as pl

from common import list_days, load_clean, take_days
from settings import (FACTOR, FOLDERS, FULL_FILES, HOURS, MIN_ACTIVE_DAY_SHARE,
                      MIN_CHANGE, MIN_CHANGED_DAY_SHARE, MIN_DAY_KWH, REPLAY_DAYS,
                      SEED, SPLITS, THEFT_DAYS, THEFT_DAYS_SHARE, THEFT_RATE, WORK,
                      YEAR, dataset_folder)
from theft_models import CLASS_NAMES, apply_theft, peak_start

LABELS = [f"y{hour:02d}" for hour in range(24)]
CHUNK = 365_000                # days that we write at one time

# Share of each class when --mix is "weighted".
WEIGHTS = [20, 14, 13, 12, 5, 8, 7, 6, 4, 3, 5, 3]


def choose_classes(meters, rate, mix, rng):
    """Give class 0 to normal meters and class 1 to 12 to theft meters."""
    count = int(rate * meters + 0.5)
    shares = np.ones(12) if mix == "uniform" else np.array(WEIGHTS)
    exact = count * shares / shares.sum()
    number = np.floor(exact).astype(int)
    largest_rest = np.argsort(-(exact - number), kind="stable")
    number[largest_rest[:count - number.sum()]] += 1

    classes = np.zeros(meters, dtype=int)
    thieves = rng.permutation(meters)[:count]
    classes[thieves] = np.repeat(np.arange(1, 13), number)
    return classes


def choose_splits(classes, rng):
    """Divide each class between the splits. A meter is in one split only."""
    splits = np.empty(len(classes), dtype=object)
    limits = np.cumsum(list(SPLITS.values()))
    for theft_class in np.unique(classes):
        members = rng.permutation(np.nonzero(classes == theft_class)[0])
        ends = np.round(limits * len(members)).astype(int)
        parts = np.split(members, ends[:-1])
        for name, part in zip(SPLITS, parts):
            splits[part] = name
    return splits


def lowest_day(x):
    """Return the day with the lowest use. Ignore days with almost no use."""
    total = x.sum(axis=1)
    return x[np.argmin(np.where(total >= MIN_DAY_KWH, total, np.inf))]


def split_years(days):
    """Divide a record into years. The last year also has the remaining days."""
    count = days // YEAR
    ends = [YEAR * (number + 1) for number in range(count - 1)] + [days]
    return [(YEAR * number, end) for number, end in enumerate(ends)]


def possible_starts(kwh, length):
    """Return the days of one year on which a theft period can start.

    The home must have regular use in the 30 days before the theft and in the
    theft period. A theft from an empty home has no effect.
    """
    active = kwh.sum(axis=1) >= MIN_DAY_KWH
    count = np.concatenate([[0], np.cumsum(active)])
    start = np.arange(REPLAY_DAYS, len(kwh) - length + 1)
    before = (count[start] - count[start - REPLAY_DAYS]) / REPLAY_DAYS
    during = (count[start + length] - count[start]) / length
    return start[(before >= MIN_ACTIVE_DAY_SHARE) & (during >= MIN_ACTIVE_DAY_SHARE)]


def has_effect(true, false):
    """Tell if a theft changes sufficient days and sufficient energy."""
    changed = np.abs(true.astype(np.float64) - false)
    changed_days = (changed > 0.0005).any(axis=1).mean()
    return (changed_days >= MIN_CHANGED_DAY_SHARE
            and changed.sum() >= MIN_CHANGE * true.sum(dtype=np.float64))


def add_theft(kwh, reported, first_row, days, classes, rng):
    """Put the theft in reported and return one record for each theft period.

    reported is a copy of the true readings kwh. A theft meter has one theft
    period in each year of its record.
    """
    events = []
    for meter in np.nonzero(classes)[0]:
        theft_class = int(classes[meter])
        for year_start, year_end in split_years(int(days[meter])):
            length = int(rng.choice(THEFT_DAYS, p=THEFT_DAYS_SHARE))
            year_row = first_row[meter] + year_start
            year = np.array(kwh[year_row:first_row[meter] + year_end])
            starts = possible_starts(year, length)
            while True:
                first_in_year = rng.choice(starts)
                first = int(year_row + first_in_year)
                factor = round(float(rng.uniform(*FACTOR)), 3)
                true = kwh[first:first + length]
                start = peak_start(true)
                old_day = lowest_day(kwh[first - REPLAY_DAYS:first])
                false = apply_theft(true, theft_class, factor, start, old_day, rng)
                if has_effect(true, false):
                    break
                starts = starts[starts != first_in_year]     # try a different day
            reported[first:first + length] = false
            events.append({
                "row": meter, "theft_class": theft_class,
                "class_name": CLASS_NAMES[theft_class],
                "first_day": first, "days": length,
                "factor": factor if theft_class in (1, 4, 6, 7, 8, 11) else None,
                "window_start_hour": start if theft_class in (2, 4, 11) else None,
            })
    return events


def day_table(ids, dates, values, filled, changed, classes):
    """Make a table with one row for each day of each meter."""
    theft_day = changed.any(axis=1)
    columns = {"meter_id": ids, "date": dates}
    for hour, name in enumerate(HOURS):
        columns[name] = values[:, hour]
    columns["hours_filled"] = filled
    columns["theft"] = theft_day.astype(np.uint8)
    columns["theft_class"] = (theft_day * classes).astype(np.uint8)
    for hour, name in enumerate(LABELS):
        columns[name] = changed[:, hour].astype(np.uint8)
    return pl.DataFrame(columns)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    parser.add_argument("--rate", type=float, default=THEFT_RATE)
    parser.add_argument("--mix", choices=["uniform", "weighted"], default="uniform")
    parser.add_argument("--out", type=Path, help="folder for the CSV files")
    options = parser.parse_args()

    folder = options.out or dataset_folder(options.name)
    data = folder / "data"
    data.mkdir(parents=True, exist_ok=True)
    kwh, filled, meters = load_clean(options.name)
    ids = meters["meter_id"].to_numpy()
    days = meters["days"].to_numpy()
    first_row, owner, dates = list_days(meters)

    rng = np.random.default_rng(SEED)
    classes = choose_classes(len(ids), options.rate, options.mix, rng)
    splits = choose_splits(classes, rng)

    # Keep the reported readings in a file, because they can use much memory.
    copy = WORK / options.name / "reported.bin"
    shutil.copyfile(WORK / options.name / "kwh.bin", copy)
    reported = np.memmap(copy, dtype=np.float32, mode="r+", shape=kwh.shape)
    events = add_theft(kwh, reported, first_row, days, classes, rng)

    def write_days(path, rows):
        """Write the selected days with their labels."""
        with open(path, "wb") as file:
            for first in range(0, len(rows), CHUNK):
                part = rows[first:first + CHUNK]
                days_reported = take_days(reported, part)
                changed = days_reported != take_days(kwh, part)
                table = day_table(ids[owner[part]], dates[part], days_reported,
                                  filled[part], changed, classes[owner[part]])
                table.write_csv(file, include_header=first == 0)

    # Write one file with all meters, then one file for each split.
    write_days(data / f"{FULL_FILES[options.name]}.csv", np.arange(len(kwh)))
    for split in SPLITS:
        rows = np.nonzero((splits == split)[owner])[0]
        write_days(data / f"{split}.csv", rows)

    # Write the true readings of the theft days.
    rows = np.concatenate([np.arange(event["first_day"],
                                     event["first_day"] + event["days"])
                           for event in events])
    rows = rows[(reported[rows] != kwh[rows]).any(axis=1)]
    true = pl.DataFrame({"meter_id": ids[owner[rows]], "date": dates[rows]})
    true = true.hstack(pl.DataFrame(kwh[rows], schema=HOURS))
    true.write_csv(data / "true_readings_of_theft_days.csv")

    # Write the theft list and the meter list.
    table = pl.DataFrame(events, infer_schema_length=None)
    first = table["first_day"].to_numpy()
    last = first + table["days"].to_numpy() - 1
    table.select(
        pl.Series("meter_id", ids[table["row"].to_numpy()]),
        "theft_class", "class_name",
        pl.Series("start_date", dates[first]), pl.Series("end_date", dates[last]),
        "days", "factor", "window_start_hour",
    ).write_csv(data / "theft_events.csv")
    meters.with_columns(
        pl.Series("split", splits.tolist()),
        pl.Series("theft", (classes > 0).astype(int)),
        pl.Series("theft_class", classes),
    ).write_csv(data / "meters.csv")
    del reported
    copy.unlink()
    print(options.name, len(ids), "meters,", int((classes > 0).sum()), "with theft,",
          len(events), "theft periods")


if __name__ == "__main__":
    main()
