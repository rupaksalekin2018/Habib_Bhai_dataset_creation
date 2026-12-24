"""Check one finished dataset against the clean source readings.

Example:  python check_dataset.py fluvius
The script reads the CSV files again. It does not use theft_models.py.
"""

import argparse
import hashlib
import shutil
from pathlib import Path

import numpy as np
import polars as pl

from common import list_days, load_clean, take_days
from make_dataset import LABELS
from settings import (FACTOR, FOLDERS, FULL_FILES, HOURS, PEAK_HOURS,
                      MIN_ACTIVE_DAY_SHARE, MIN_CHANGE, MIN_CHANGED_DAY_SHARE,
                      MIN_DAY_KWH, REPLAY_DAYS, SPLITS, THEFT_DAYS, WORK, YEAR,
                      dataset_folder)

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


def check_events(events, first_days, true, reported):
    """Calculate the validity, energy loss and profile change of each event."""
    results = []
    for event, first in zip(events.iter_rows(named=True), first_days):
        part = slice(first, first + event["days"])
        x = true[part].astype(np.float64)
        y = reported[part].astype(np.float64)
        before = true[first - REPLAY_DAYS:first]
        loss = (x - y).sum()
        change = np.abs(x - y).sum()
        changed_days = (np.abs(x - y) > 0.0005).any(axis=1).mean()
        effect_ok = (changed_days >= MIN_CHANGED_DAY_SHARE
                     and change >= MIN_CHANGE * x.sum())
        if event["theft_class"] in (9, 10, 11):
            energy_ok = (np.abs((x - y).sum(axis=1)).max() < DAY_ERROR
                         and change > DAY_ERROR)
        else:
            energy_ok = loss > DAY_ERROR
        results.append({
            "meter_id": event["meter_id"], "theft_class": event["theft_class"],
            "valid": bool(energy_ok and effect_ok and (y >= 0).all()
                          and event_is_correct(x, y, event, before)),
            "energy_loss_percent": 100 * loss / x.sum(),
            "profile_change_percent": 100 * change / x.sum(),
        })
    return pl.DataFrame(results)


def wrong_periods(events, meters, first_days, first_row, row, true):
    """Count the errors in the number, the place and the length of the periods."""
    place = first_days - first_row[row]
    days = meters["days"].to_numpy()
    years = np.maximum(days // YEAR, 1)
    length = events["days"].to_numpy()
    last_year = years[row] - 1
    year = np.minimum(place // YEAR, last_year)
    year_end = np.where(year == last_year, days[row], (year + 1) * YEAR)
    bad = (~np.isin(length, THEFT_DAYS)
           | (place - year * YEAR < REPLAY_DAYS) | (place + length > year_end))

    # The home must have regular use before the theft and during the theft.
    for number, (first, days_of_theft) in enumerate(zip(first_days, length)):
        for part in (true[first - REPLAY_DAYS:first], true[first:first + days_of_theft]):
            active_days = (part.sum(axis=1) >= MIN_DAY_KWH).sum()
            bad[number] |= active_days < MIN_ACTIVE_DAY_SHARE * len(part)

    # A theft meter has one period in each year. A normal meter has none.
    expected = np.where(meters["theft"].to_numpy() == 1, years, 0)
    found = np.bincount(row, minlength=len(days))
    different_years = len(np.unique(np.stack([row, year]), axis=1).T)
    return int(bad.sum() + (found != expected).sum() + len(row) - different_years)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    parser.add_argument("--folder", type=Path)
    options = parser.parse_args()
    folder = options.folder or dataset_folder(options.name)
    data, report = folder / "data", folder / "quality_report"
    report.mkdir(exist_ok=True)

    true, filled, clean_meters = load_clean(options.name)
    first_row, owner, dates = list_days(clean_meters)
    meters = pl.read_csv(data / "meters.csv", try_parse_dates=True)
    events = pl.read_csv(data / "theft_events.csv", infer_schema_length=None,
                         try_parse_dates=True)
    ids = meters["meter_id"].to_numpy()
    classes = meters["theft_class"].to_numpy()
    split_of = meters["split"].to_numpy()
    if not meters.select(clean_meters.columns).equals(clean_meters):
        raise SystemExit("The meter list does not agree with the source.")

    # Find the place of each theft period in the clean readings.
    event_row = np.searchsorted(ids, events["meter_id"].to_numpy())
    first_days = first_row[event_row] + (
        events["start_date"] - meters["start_date"][event_row]).dt.total_days().to_numpy()
    in_event = np.zeros(len(true), dtype=bool)
    for first, length in zip(first_days, events["days"]):
        in_event[first:first + length] = True

    failures = dict.fromkeys([
        "missing or repeated rows", "empty readings",
        "changed readings outside the theft period",
        "wrong hour labels", "wrong day labels", "wrong class labels",
        "wrong gap counts", "meters in the wrong split",
        "readings that differ between the files",
        "meters with the same true readings"], 0)
    codes = {hashlib.md5(true[first:first + days].tobytes()).digest()
             for first, days in zip(first_row, meters["days"])}
    failures["meters with the same true readings"] = len(ids) - len(codes)

    checked = WORK / options.name / "checked.bin"
    checked.unlink(missing_ok=True)
    theft_days = 0
    files = {FULL_FILES[options.name]: np.arange(len(true))}
    for split in SPLITS:
        files[split] = np.nonzero((split_of == split)[owner])[0]
    for file_name, rows in files.items():
        batches = pl.scan_csv(
            data / f"{file_name}.csv", try_parse_dates=True,
            schema_overrides={name: pl.Float32 for name in HOURS},
        ).collect_batches(chunk_size=365_000, maintain_order=True)
        seen = 0
        for table in batches:
            # The rows must be in the order of meter and date.
            place = rows[seen:seen + len(table)]
            if len(place) < len(table):
                raise SystemExit(f"{file_name}.csv has too many rows.")
            seen += len(table)
            failures["missing or repeated rows"] += int((
                (table["meter_id"].to_numpy() != ids[owner[place]])
                | (table["date"].to_numpy().astype("datetime64[D]") != dates[place])
            ).sum())

            y = table.select(HOURS).to_numpy()
            labels = table.select(LABELS).to_numpy() == 1
            theft = table["theft"].to_numpy() == 1
            changed = take_days(true, place) != y
            failures["empty readings"] += int(np.isnan(y).sum())
            failures["changed readings outside the theft period"] += int(
                changed[~in_event[place]].sum())
            failures["wrong hour labels"] += int((labels != changed).sum())
            failures["wrong day labels"] += int((theft != changed.any(axis=1)).sum())
            failures["wrong class labels"] += int((
                table["theft_class"].to_numpy() != theft * classes[owner[place]]).sum())
            failures["wrong gap counts"] += int(
                (table["hours_filled"].to_numpy() != filled[place]).sum())
            if file_name in SPLITS:
                # The file with all meters came first. Compare the split with it.
                failures["readings that differ between the files"] += int(
                    (take_days(reported, place) != y).sum())
            else:
                with open(checked, "ab") as file:
                    y.astype(np.float32).tofile(file)
                theft_days += int(theft.sum())
        if seen < len(rows):
            raise SystemExit(f"{file_name}.csv has missing rows.")
        if file_name not in SPLITS:
            reported = np.memmap(checked, dtype=np.float32, mode="r", shape=true.shape)
    failures["meters in the wrong split"] = int((~np.isin(split_of, list(SPLITS))).sum())

    results = check_events(events, first_days, true, reported)
    del reported
    checked.unlink()
    failures["events that do not agree with their class"] = int(
        (~results["valid"]).sum())
    failures["theft periods with a wrong number, place or length"] = wrong_periods(
        events, meters, first_days, first_row, event_row, true)
    count = np.bincount(classes, minlength=13)
    failures["theft classes without meters"] = int((count == 0).sum())

    summary = pl.DataFrame({"check": list(failures),
                            "failures": list(failures.values())})
    summary.write_csv(report / "checks.csv")

    by_class = results.group_by("theft_class").agg(
        pl.len().alias("theft_periods"),
        (100 * pl.col("valid").mean()).alias("valid_percent"),
        *[pl.col(name).quantile(q, "linear").round(2).alias(f"{name}_{label}")
          for name in ("energy_loss_percent", "profile_change_percent")
          for q, label in ((0.25, "q1"), (0.5, "median"), (0.75, "q3"))],
    )
    split_count = meters.filter(pl.col("theft") == 1).group_by("theft_class").agg(
        *[(pl.col("split") == s).sum().alias(f"{s}_meters") for s in SPLITS])
    by_class.join(split_count, on="theft_class").sort("theft_class").write_csv(
        report / "theft_classes.csv")

    # Compare the theft rate of meters with few and with many filled hours.
    days = meters["days"].to_numpy()
    share = 100 * np.add.reduceat(filled.astype(np.int64), first_row) / (days * 24)
    pl.DataFrame({"filled": share, "theft": classes > 0}).with_columns(
        pl.when(pl.col("filled") == 0).then(pl.lit("0"))
        .when(pl.col("filled") <= 0.1).then(pl.lit("0 to 0.1"))
        .when(pl.col("filled") <= 0.5).then(pl.lit("0.1 to 0.5"))
        .otherwise(pl.lit("0.5 to 1.0")).alias("filled_hours_percent")
    ).group_by("filled_hours_percent").agg(
        pl.len().alias("meters"), pl.col("theft").sum().alias("theft_meters"),
        (100 * pl.col("theft").mean()).round(2).alias("theft_percent"),
    ).sort("filled_hours_percent").write_csv(report / "filled_hours.csv")

    shutil.copyfile(WORK / options.name / "selection.csv", report / "selection.csv")

    # Count the theft periods of each length.
    events.group_by("days").agg(
        pl.len().alias("theft_periods"),
        (100 * pl.len() / len(events)).round(2).alias("percent"),
    ).sort("days").write_csv(report / "theft_lengths.csv")

    size = {
        "meters": len(ids), "theft meters": int((classes > 0).sum()),
        "theft meters percent": round(100 * (classes > 0).mean(), 3),
        "shortest record in days": int(days.min()),
        "median record in days": int(np.median(days)),
        "longest record in days": int(days.max()),
        "full years of all meters": int((days // YEAR).sum()),
        "meter-days": len(true), "hourly readings": true.size,
        "filled hours percent": round(100 * filled.sum() / true.size, 4),
        "theft periods": len(events), "theft days": theft_days,
        "theft days percent": round(100 * theft_days / len(true), 3)}
    size = pl.DataFrame({"item": list(size), "value": list(size.values())},
                        strict=False)
    size.write_csv(report / "size.csv")
    with pl.Config(tbl_rows=30, fmt_str_lengths=60):
        print(options.name, size, summary, by_class.sort("theft_class"))
    if summary["failures"].sum():
        raise SystemExit("The dataset has failures.")


if __name__ == "__main__":
    main()
