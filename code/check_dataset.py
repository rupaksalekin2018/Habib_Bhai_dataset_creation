"""Check all the variants of one source against the clean source readings.

Example:  python check_dataset.py fluvius
The script reads the CSV files again. It does not use theft_models.py.
"""

import argparse
import hashlib
import shutil

import numpy as np
import polars as pl

from common import list_days, load_clean, take_days
from settings import (CHUNK, CLASS_WEIGHTS, FACTOR, FOLDERS, FULL_FILES, HOURS,
                      LABELS, MIN_ACTIVE_DAY_SHARE, MIN_CHANGE,
                      MIN_CHANGED_DAY_SHARE, MIN_DAY_KWH, PEAK_HOURS, RATES,
                      REFERENCE, REPLAY_DAYS, SPLITS, THEFT_DAYS, WORK, YEAR,
                      dataset_folder, variant_folder)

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


def check_events(events, first_days, true, rows, reported):
    """Calculate the validity, energy loss and profile change of each event.

    reported has the changed days. rows gives their places in the clean readings.
    """
    results = []
    for event, first in zip(events.iter_rows(named=True), first_days):
        x = true[first:first + event["days"]].astype(np.float64)
        y = x.copy()
        begin, end = np.searchsorted(rows, [first, first + event["days"]])
        y[rows[begin:end] - first] = reported[begin:end]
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


def read_days(path):
    """Read a CSV file with days in parts."""
    return pl.scan_csv(
        path, try_parse_dates=True,
        schema_overrides={name: pl.Float32 for name in HOURS},
    ).collect_batches(chunk_size=CHUNK, maintain_order=True)


def wrong_rows(table, place, ids, owner, dates):
    """Count the rows that do not have the expected meter and date."""
    return int(((table["meter_id"].to_numpy() != ids[owner[place]])
                | (table["date"].to_numpy().astype("datetime64[D]") != dates[place])
                ).sum())


def check_profiles(path, true, filled, ids, owner, dates):
    """Compare the file with the true readings with the clean source readings."""
    failures = dict.fromkeys(["rows", "empty", "gaps", "readings"], 0)
    seen = 0
    for table in read_days(path):
        place = np.arange(seen, seen + len(table))
        seen += len(table)
        if seen > len(true):
            raise SystemExit("load_profiles.csv has too many rows.")
        x = table.select(HOURS).to_numpy()
        failures["rows"] += wrong_rows(table, place, ids, owner, dates)
        failures["empty"] += int(np.isnan(x).sum())
        failures["gaps"] += int((table["hours_filled"].to_numpy() != filled[place]).sum())
        failures["readings"] += int((x != take_days(true, place)).sum())
    failures["rows"] += len(true) - seen
    return failures


def check_full_files(folder, name, split_of, true, rows, reported, ids, owner, dates,
                     classes):
    """Count the errors in the full file and in the three split files."""
    errors = 0
    files = {FULL_FILES[name]: np.arange(len(true))}
    for split in SPLITS:
        files[split] = np.nonzero((split_of == split)[owner])[0]
    for file_name, places in files.items():
        seen = 0
        for table in read_days(folder / f"{file_name}.csv"):
            place = places[seen:seen + len(table)]
            if len(place) < len(table):
                raise SystemExit(f"{file_name}.csv has too many rows.")
            seen += len(table)
            errors += wrong_rows(table, place, ids, owner, dates)

            # Put the theft days in the true readings. Then compare the result.
            x = take_days(true, place)
            y = x.copy()
            begin, end = np.searchsorted(rows, [place[0], place[-1] + 1])
            inside = np.isin(rows[begin:end], place)
            theft_rows = rows[begin:end][inside]
            y[np.searchsorted(place, theft_rows)] = reported[begin:end][inside]
            changed = x != y
            theft = changed.any(axis=1)
            errors += int((table.select(HOURS).to_numpy() != y).sum())
            errors += int((table.select(LABELS).to_numpy() != changed).sum())
            errors += int((table["theft"].to_numpy() != theft).sum())
            errors += int((table["theft_class"].to_numpy()
                           != theft * classes[owner[place]]).sum())
        errors += len(places) - seen
    return errors


def check_variant(name, percent, mix, clean):
    """Return the failures, the events and the meters of one variant."""
    true, filled, clean_meters, first_row, owner, dates, profiles = clean
    folder = variant_folder(name, percent, mix)
    meters = pl.read_csv(folder / "meters.csv", try_parse_dates=True)
    events = pl.read_csv(folder / "theft_events.csv", infer_schema_length=None,
                         try_parse_dates=True)
    if not meters.select(clean_meters.columns).equals(clean_meters):
        raise SystemExit("The meter list does not agree with the source.")
    ids = meters["meter_id"].to_numpy()
    classes = meters["theft_class"].to_numpy()
    split_of = meters["split"].to_numpy()

    # Find the place of each theft period and of each theft day.
    def find_rows(table, column):
        row = np.searchsorted(ids, table["meter_id"].to_numpy())
        after = (table[column] - meters["start_date"][row]).dt.total_days().to_numpy()
        return row, first_row[row] + after

    event_row, first_days = find_rows(events, "start_date")
    in_event = np.zeros(len(true), dtype=bool)
    for first, length in zip(first_days, events["days"]):
        in_event[first:first + length] = True

    types = {hour: pl.Float32 for hour in HOURS}
    table = pl.read_csv(folder / "theft_days.csv", try_parse_dates=True,
                        schema_overrides=types)
    before = pl.read_csv(folder / "true_readings_of_theft_days.csv",
                         try_parse_dates=True, schema_overrides=types)
    day_row, rows = find_rows(table, "date")
    x, y = true[rows], table.select(HOURS).to_numpy()
    changed = x != y
    results = check_events(events, first_days, true, rows, y)
    count = np.bincount(classes, minlength=13)
    target = np.array(CLASS_WEIGHTS[mix]) / sum(CLASS_WEIGHTS[mix]) * count[1:].sum()

    failures = {
        "missing or repeated rows": profiles["rows"] + int((np.diff(rows) <= 0).sum())
        + wrong_rows(table, rows, ids, owner, dates)
        + wrong_rows(before, rows, ids, owner, dates),
        "empty readings": profiles["empty"] + int(np.isnan(y).sum()),
        "changed readings outside the theft period": profiles["readings"]
        + int(changed[~in_event[rows]].sum()),
        "wrong hour labels": int((table.select(LABELS).to_numpy() != changed).sum()),
        "wrong day labels": int((table["theft"].to_numpy() != changed.any(axis=1)).sum()),
        "wrong class labels": int(
            (table["theft_class"].to_numpy() != classes[day_row]).sum()
            + (events["theft_class"].to_numpy() != classes[event_row]).sum()),
        "wrong gap counts": profiles["gaps"]
        + int((table["hours_filled"].to_numpy() != filled[rows]).sum()),
        "meters in the wrong split": int((split_of != clean_splits(name)).sum()),
        "readings that differ between the files": int(
            (before.select(HOURS).to_numpy() != x).sum()),
        "meters with the same true readings": profiles["copies"],
        "events that do not agree with their class": int((~results["valid"]).sum()),
        "theft periods with a wrong number, place or length": wrong_periods(
            events, meters, first_days, first_row, event_row, true),
        "theft classes without meters": int((count == 0).sum()),
        "wrong number of theft meters": abs(
            int(count[1:].sum()) - int(percent / 100 * len(ids) + 0.5)),
        "classes with a wrong number of meters": int(
            (np.abs(count[1:] - target) > 1.001).sum()),
    }
    if (folder / f"{FULL_FILES[name]}.csv").exists():
        failures["readings that differ between the files"] += check_full_files(
            folder, name, split_of, true, rows, y, ids, owner, dates, classes)
    return failures, results, events, meters, len(rows)


def clean_splits(name):
    """Return the split of each meter from the metadata."""
    path = dataset_folder(name) / "metadata" / "customer_splits.csv"
    return pl.read_csv(path)["split"].to_numpy()


def class_table(results, meters):
    """Return the theft meters, the periods and the effect of each class."""
    by_class = results.group_by("theft_class").agg(
        pl.len().alias("theft_periods"),
        (100 * pl.col("valid").mean()).alias("valid_percent"),
        *[pl.col(name).quantile(q, "linear").round(2).alias(f"{name}_{label}")
          for name in ("energy_loss_percent", "profile_change_percent")
          for q, label in ((0.25, "q1"), (0.5, "median"), (0.75, "q3"))],
    )
    split_count = meters.filter(pl.col("theft") == 1).group_by("theft_class").agg(
        *[(pl.col("split") == s).sum().alias(f"{s}_meters") for s in SPLITS])
    return by_class.join(split_count, on="theft_class").sort("theft_class")


def variant_row(percent, mix, by_class, results, meters, theft_days, all_days):
    """Return one line for the summary of the variants."""
    row = {"rate_percent": percent, "mix": mix, "meters": len(meters),
           "theft_meters": int(meters["theft"].sum())}
    for split in SPLITS:
        row[f"{split}_theft_meters"] = int(by_class[f"{split}_meters"].sum())
    row |= {"theft_periods": len(results), "theft_days": theft_days,
            "theft_days_percent": round(100 * theft_days / all_days, 3),
            "energy_loss_percent_median": round(
                results["energy_loss_percent"].median(), 2)}
    for split in SPLITS:
        missing = by_class.filter(pl.col(f"{split}_meters") == 0)["theft_class"]
        row[f"classes_not_in_{split}"] = " ".join(map(str, missing))
    return row


def report_reference(name, report, results, events, meters, by_class, theft_days, clean):
    """Write the detailed tables of the reference variant."""
    true, filled, _, first_row, *_ = clean
    by_class.write_csv(report / "theft_classes.csv")
    classes = meters["theft_class"].to_numpy()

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

    shutil.copyfile(WORK / name / "selection.csv", report / "selection.csv")

    # Count the theft periods of each length.
    events.group_by("days").agg(
        pl.len().alias("theft_periods"),
        (100 * pl.len() / len(events)).round(2).alias("percent"),
    ).sort("days").write_csv(report / "theft_lengths.csv")

    size = {
        "meters": len(meters), "theft meters": int((classes > 0).sum()),
        "theft meters percent": round(100 * (classes > 0).mean(), 3),
        "shortest record in days": int(days.min()),
        "median record in days": int(np.median(days)),
        "longest record in days": int(days.max()),
        "full years of all meters": int((days // YEAR).sum()),
        "meter-days": len(true), "hourly readings": true.size,
        "filled hours percent": round(100 * filled.sum() / true.size, 4),
        "theft periods": len(events), "theft days": theft_days,
        "theft days percent": round(100 * theft_days / len(true), 3)}
    pl.DataFrame({"item": list(size), "value": list(size.values())},
                 strict=False).write_csv(report / "size.csv")


def compare_variants(failures, theft_meters):
    """Check that the rates are nested and that the two mixes have the same meters."""
    for (percent, mix), found in theft_meters.items():
        higher = [rate for rate in RATES if rate > percent]
        lost = found - theft_meters[higher[0], mix] if higher else set()
        failures[percent, mix]["theft meters that are not in the next rate"] = len(lost)
        failures[percent, mix]["theft meters that are not in the uniform mix"] = len(
            found ^ theft_meters[percent, "uniform"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    name = parser.parse_args().name
    folder = dataset_folder(name)
    report = folder / "quality_report"
    report.mkdir(exist_ok=True)

    true, filled, clean_meters = load_clean(name)
    first_row, owner, dates = list_days(clean_meters)
    profiles = check_profiles(folder / "standardized" / "load_profiles.csv", true,
                              filled, clean_meters["meter_id"].to_numpy(), owner, dates)
    codes = {hashlib.md5(true[first:first + days].tobytes()).digest()
             for first, days in zip(first_row, clean_meters["days"])}
    profiles["copies"] = len(clean_meters) - len(codes)
    clean = (true, filled, clean_meters, first_row, owner, dates, profiles)

    failures, theft_meters, summary, class_tables = {}, {}, [], []
    for percent in RATES:
        for mix in CLASS_WEIGHTS:
            found, results, events, meters, theft_days = check_variant(
                name, percent, mix, clean)
            by_class = class_table(results, meters)
            failures[percent, mix] = found
            theft_meters[percent, mix] = set(
                meters.filter(pl.col("theft") == 1)["meter_id"])
            summary.append(variant_row(percent, mix, by_class, results, meters,
                                       theft_days, len(true)))
            class_tables.append(by_class.select(
                pl.lit(percent).alias("rate_percent"), pl.lit(mix).alias("mix"),
                pl.all()))
            if (percent, mix) == REFERENCE:
                report_reference(name, report, results, events, meters, by_class,
                                 theft_days, clean)
            print(name, percent, mix, "failures:", sum(found.values()), flush=True)
    compare_variants(failures, theft_meters)

    checks = pl.DataFrame({"check": list(failures[REFERENCE])}).with_columns(
        pl.Series(f"{percent:02d}pct_{mix}", list(found.values()))
        for (percent, mix), found in failures.items())
    checks.write_csv(report / "checks.csv")
    total = [sum(found.values()) for found in failures.values()]
    pl.DataFrame(summary).with_columns(pl.Series("failed_checks", total)).write_csv(
        folder / "metadata" / "variant_summary.csv")
    pl.concat(class_tables).write_csv(folder / "metadata" / "variant_classes.csv")
    print(len(checks), "checks for each of", len(failures), "variants")
    if sum(total):
        raise SystemExit("The dataset has failures.")


if __name__ == "__main__":
    main()
