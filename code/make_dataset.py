"""Add theft to the clean hourly readings and write the CSV files.

Example:  python make_dataset.py fluvius
"""

import argparse
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import polars as pl

from settings import (FACTOR, FOLDERS, HOURS, MIN_DAY_KWH, PERIODS,
                      REPLAY_DAYS, SEED, SPLITS, THEFT_DAYS, THEFT_RATE, WORK,
                      dataset_folder)
from theft_models import CLASS_NAMES, apply_theft, peak_start

LABELS = [f"y{hour:02d}" for hour in range(24)]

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


def add_theft(kwh, classes, rng):
    """Return the reported readings and one record for each theft meter."""
    reported = np.array(kwh)
    events = []
    days = kwh.shape[1]
    for meter in np.nonzero(classes)[0]:
        length = int(rng.integers(THEFT_DAYS[0], THEFT_DAYS[1] + 1))
        first = int(rng.integers(REPLAY_DAYS, days - length + 1))
        factor = round(float(rng.uniform(*FACTOR)), 3)
        true = kwh[meter, first:first + length]
        start = peak_start(true)
        old_day = lowest_day(kwh[meter, first - REPLAY_DAYS:first])

        theft_class = int(classes[meter])
        reported[meter, first:first + length] = apply_theft(
            true, theft_class, factor, start, old_day, rng)
        events.append({
            "row": meter, "theft_class": theft_class,
            "class_name": CLASS_NAMES[theft_class],
            "first_day": first, "days": length,
            "factor": factor if theft_class in (1, 4, 6, 7, 8, 11) else None,
            "window_start_hour": start if theft_class in (2, 4, 11) else None,
        })
    return reported, events


def day_table(ids, dates, values, filled, changed, classes):
    """Make a table with one row for each meter and day."""
    meters, days = values.shape[:2]
    theft_day = changed.any(axis=2)
    columns = {"meter_id": np.repeat(ids, days),
               "date": np.tile(dates, meters)}
    for hour, name in enumerate(HOURS):
        columns[name] = values[:, :, hour].ravel()
    columns["hours_filled"] = filled.ravel()
    columns["theft"] = theft_day.ravel().astype(np.uint8)
    columns["theft_class"] = (theft_day * classes[:, None]).ravel().astype(np.uint8)
    for hour, name in enumerate(LABELS):
        columns[name] = changed[:, :, hour].ravel().astype(np.uint8)
    return pl.DataFrame(columns)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    parser.add_argument("--rate", type=float, default=THEFT_RATE)
    parser.add_argument("--mix", choices=["uniform", "weighted"], default="uniform")
    parser.add_argument("--out", type=Path, help="folder for the CSV files")
    options = parser.parse_args()

    folder = options.out or dataset_folder(options.name)
    (folder / "data").mkdir(parents=True, exist_ok=True)
    kwh = np.load(WORK / options.name / "kwh.npy", mmap_mode="r")
    filled = np.load(WORK / options.name / "hours_filled.npy")
    meters = pl.read_csv(WORK / options.name / "meters.csv")
    ids = meters["meter_id"].to_numpy()

    rng = np.random.default_rng(SEED)
    classes = choose_classes(len(ids), options.rate, options.mix, rng)
    splits = choose_splits(classes, rng)
    reported, events = add_theft(kwh, classes, rng)

    first_day = date.fromisoformat(PERIODS[options.name][0])
    dates = np.array([str(first_day + timedelta(days=d))
                      for d in range(kwh.shape[1])])

    # Write the readings. One file for each split.
    for split in SPLITS:
        rows = np.nonzero(splits == split)[0]
        with open(folder / "data" / f"{split}.csv", "wb") as file:
            for first in range(0, len(rows), 1000):
                part = rows[first:first + 1000]
                changed = reported[part] != kwh[part]
                table = day_table(ids[part], dates, reported[part],
                                  filled[part], changed, classes[part])
                table.write_csv(file, include_header=first == 0)

    # Write the true readings of the theft days.
    rows = np.nonzero(classes)[0]
    changed = reported[rows] != kwh[rows]
    table = day_table(ids[rows], dates, kwh[rows], filled[rows], changed,
                      classes[rows])
    table.filter(pl.col("theft") == 1).select("meter_id", "date", *HOURS).write_csv(
        folder / "data" / "true_readings_of_theft_days.csv")

    # Write the theft list and the meter list.
    table = pl.DataFrame(events, infer_schema_length=None)
    first = table["first_day"].to_numpy()
    last = first + table["days"].to_numpy() - 1
    table.select(
        pl.Series("meter_id", ids[table["row"].to_numpy()]),
        "theft_class", "class_name",
        pl.Series("start_date", dates[first]), pl.Series("end_date", dates[last]),
        "days", "factor", "window_start_hour",
    ).write_csv(folder / "data" / "theft_events.csv")
    meters.with_columns(
        pl.Series("split", splits.tolist()),
        pl.Series("theft", (classes > 0).astype(int)),
        pl.Series("theft_class", classes),
    ).write_csv(folder / "data" / "meters.csv")
    print(options.name, len(ids), "meters,", int((classes > 0).sum()), "with theft")


if __name__ == "__main__":
    main()
