"""Check one finished dataset against the clean source readings.

Example:  python check_dataset.py fluvius
The script reads the CSV files again. It does not use theft_models.py.
"""

import argparse
import hashlib
from datetime import date
from pathlib import Path

import numpy as np
import polars as pl

from make_dataset import LABELS
from settings import (FACTOR, FOLDERS, HOURS, PEAK_HOURS, PERIODS, REPLAY_DAYS,
                      SPLITS, WORK, dataset_folder)

READING_ERROR = 0.0011     # kWh, for one hour. Readings have a step of 0.001 kWh.
DAY_ERROR = 0.0125         # kWh, for 24 rounded hours


def event_is_correct(x, y, event, before):
    """Compare the reported readings y with the equation of the class."""
    c, factor = event["theft_class"], event["factor"]
    day_mean = x.mean(axis=1, keepdims=True)
    window = np.zeros(24, dtype=bool)
    if event["window_start_hour"] is not None:
        start = event["window_start_hour"]
        window[start:start + PEAK_HOURS] = True

    if c == 1:
        expected = factor * x
    elif c == 2:
        expected = np.where(window, 0, x)
    elif c == 4:
        expected = np.where(window, factor * x, x)
    elif c == 6:
        limit = factor * x.max(axis=1, keepdims=True)
        expected = np.where(x > limit, limit, x)
    elif c == 7:
        expected = np.where(x > factor * day_mean, x - factor * day_mean, 0)
    elif c == 8:
        expected = x * (1 + (factor - 1) * np.arange(24) / 23)
    elif c == 9:
        expected = day_mean * np.ones(24)
    elif c == 10:
        expected = np.flip(x, axis=1)
    elif c == 11:
        moved = (1 - factor) * x[:, window].sum(axis=1, keepdims=True)
        expected = np.where(window, factor * x, x + moved / (24 - PEAK_HOURS))
    elif c == 12:
        # Each day is a copy of one earlier day, or the true day if that is lower.
        copied = (y != x).any(axis=1)
        copies = np.unique(y[copied], axis=0)
        known = (np.abs(before - copies[0]) < READING_ERROR).all(axis=1).any()
        lower = (y.sum(axis=1) <= x.sum(axis=1) + READING_ERROR).all()
        return len(copies) == 1 and known and lower
    else:
        # Classes 3 and 5 use a random factor for each hour. Check its range.
        base = x if c == 3 else day_mean * np.ones(24)
        return ((y >= FACTOR[0] * base - READING_ERROR)
                & (y <= FACTOR[1] * base + READING_ERROR)).all()
    return np.abs(y - expected).max() < READING_ERROR


def check_events(events, true, reported, row_of, first_day):
    """Calculate the validity, energy loss and profile change of each event."""
    results = []
    for event in events.iter_rows(named=True):
        row = row_of[event["meter_id"]]
        first = (date.fromisoformat(event["start_date"]) - first_day).days
        part = slice(first, first + event["days"])
        x = true[row, part].astype(np.float64)
        y = reported[row, part].astype(np.float64)
        before = true[row, first - REPLAY_DAYS:first]
        loss = (x - y).sum()
        change = np.abs(x - y).sum()
        if event["theft_class"] in (9, 10, 11):
            energy_ok = (np.abs((x - y).sum(axis=1)).max() < DAY_ERROR
                         and change > DAY_ERROR)
        else:
            energy_ok = loss > DAY_ERROR
        results.append({
            "meter_id": event["meter_id"], "theft_class": event["theft_class"],
            "valid": bool(energy_ok and (y >= 0).all()
                          and event_is_correct(x, y, event, before)),
            "energy_loss_percent": 100 * loss / x.sum(),
            "profile_change_percent": 100 * change / x.sum(),
        })
    return pl.DataFrame(results)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    parser.add_argument("--folder", type=Path)
    options = parser.parse_args()
    folder = options.folder or dataset_folder(options.name)
    data, report = folder / "data", folder / "quality_report"
    report.mkdir(exist_ok=True)

    true = np.load(WORK / options.name / "kwh.npy", mmap_mode="r")
    filled = np.load(WORK / options.name / "hours_filled.npy")
    meters = pl.read_csv(data / "meters.csv")
    events = pl.read_csv(data / "theft_events.csv", infer_schema_length=None)
    ids = meters["meter_id"].to_numpy()
    row_of = {meter: row for row, meter in enumerate(ids)}
    first_day, days = date.fromisoformat(PERIODS[options.name][0]), true.shape[1]
    reported = np.full(true.shape, np.nan, dtype=np.float32)
    theft_day = np.zeros(true.shape[:2], dtype=bool)

    in_event = np.zeros(true.shape[:2], dtype=bool)
    for event in events.iter_rows(named=True):
        first = (date.fromisoformat(event["start_date"]) - first_day).days
        in_event[row_of[event["meter_id"]], first:first + event["days"]] = True

    failures = dict.fromkeys([
        "missing or repeated rows", "empty readings",
        "changed readings outside the theft period",
        "wrong hour labels", "wrong day labels", "wrong class labels",
        "wrong gap counts", "meters in the wrong split",
        "meters with the same true readings"], 0)
    codes = {hashlib.md5(meter.tobytes()).digest() for meter in true}
    failures["meters with the same true readings"] = len(true) - len(codes)
    classes = meters["theft_class"].to_numpy()
    for split in SPLITS:
        members = np.nonzero(meters["split"].to_numpy() == split)[0]
        batches = pl.scan_csv(data / f"{split}.csv", schema_overrides={
            name: pl.Float32 for name in HOURS}).collect_batches(
                chunk_size=days * 1000, maintain_order=True)
        seen = 0
        for table in batches:
            row = np.searchsorted(ids, table["meter_id"].to_numpy())
            day = (table["date"].str.to_date() - first_day).dt.total_days().to_numpy()
            order = np.arange(seen, seen + len(table))
            wrong_place = (row != members[order // days]) | (day != order % days)
            failures["missing or repeated rows"] += int(wrong_place.sum())
            seen += len(table)

            y = table.select(HOURS).to_numpy()
            x = true[row, day]
            labels = table.select(LABELS).to_numpy() == 1
            theft = table["theft"].to_numpy() == 1
            reported[row, day] = y
            theft_day[row, day] = theft
            changed = x != y
            failures["empty readings"] += int(np.isnan(y).sum())
            failures["changed readings outside the theft period"] += int(
                changed[~in_event[row, day]].sum())
            failures["wrong hour labels"] += int((labels != changed).sum())
            failures["wrong day labels"] += int((theft != changed.any(axis=1)).sum())
            failures["wrong class labels"] += int(
                (table["theft_class"].to_numpy() != theft * classes[row]).sum())
            failures["wrong gap counts"] += int(
                (table["hours_filled"].to_numpy() != filled[row, day]).sum())
            failures["meters in the wrong split"] += int(
                (meters["split"].to_numpy()[row] != split).sum())
        failures["missing or repeated rows"] += abs(len(members) * days - seen)

    results = check_events(events, true, reported, row_of, first_day)
    failures["events that do not agree with their class"] = int(
        (~results["valid"]).sum())
    count = np.bincount(classes, minlength=13)
    failures["theft classes without meters"] = int((count == 0).sum())

    summary = pl.DataFrame({"check": list(failures), "failures": list(failures.values())})
    summary.write_csv(report / "checks.csv")

    by_class = results.group_by("theft_class").agg(
        pl.len().alias("meters"),
        (100 * pl.col("valid").mean()).alias("valid_percent"),
        *[pl.col(name).quantile(q, "linear").round(2).alias(f"{name}_{label}")
          for name in ("energy_loss_percent", "profile_change_percent")
          for q, label in ((0.25, "q1"), (0.5, "median"), (0.75, "q3"))],
    ).sort("theft_class")
    split_count = meters.filter(pl.col("theft") == 1).group_by("theft_class").agg(
        *[(pl.col("split") == s).sum().alias(f"{s}_meters") for s in SPLITS])
    by_class.join(split_count, on="theft_class").sort("theft_class").write_csv(
        report / "theft_classes.csv")

    # Compare the theft rate of meters with few and with many filled hours.
    share = 100 * filled.sum(axis=1) / (days * 24)
    pl.DataFrame({"filled": share, "theft": classes > 0}).with_columns(
        pl.when(pl.col("filled") == 0).then(pl.lit("0"))
        .when(pl.col("filled") <= 0.1).then(pl.lit("0 to 0.1"))
        .when(pl.col("filled") <= 0.5).then(pl.lit("0.1 to 0.5"))
        .otherwise(pl.lit("0.5 to 1.0")).alias("filled_hours_percent")
    ).group_by("filled_hours_percent").agg(
        pl.len().alias("meters"), pl.col("theft").sum().alias("theft_meters"),
        (100 * pl.col("theft").mean()).round(2).alias("theft_percent"),
    ).sort("filled_hours_percent").write_csv(report / "filled_hours.csv")

    size = pl.DataFrame({
        "item": ["meters", "days", "hourly readings", "theft meters",
                 "theft meters percent", "theft days", "theft days percent"],
        "value": [len(ids), days, true.size, int((classes > 0).sum()),
                  round(100 * (classes > 0).mean(), 3), int(theft_day.sum()),
                  round(100 * theft_day.mean(), 3)]}, strict=False)
    size.write_csv(report / "size.csv")
    print(options.name, size, summary, by_class)
    if summary["failures"].sum():
        raise SystemExit("The dataset has failures.")


if __name__ == "__main__":
    main()
