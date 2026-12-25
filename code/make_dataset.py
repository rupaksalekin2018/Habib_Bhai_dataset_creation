"""Add theft to the clean hourly readings and write the variants of one source.

Example:  python make_dataset.py fluvius
"""

import argparse

import numpy as np
import polars as pl

from common import list_days, load_clean, take_days
from settings import (CHUNK, CLASS_WEIGHTS, FACTOR, FOLDERS, HOURS, LABELS,
                      MIN_ACTIVE_DAY_SHARE, MIN_CHANGE, MIN_CHANGED_DAY_SHARE,
                      MIN_DAY_KWH, RATES, REFERENCE, REPLAY_DAYS, SEED, SPLITS,
                      THEFT_DAYS, THEFT_DAYS_SHARE, YEAR, dataset_folder,
                      variant_folder)
from theft_models import CLASS_NAMES, apply_theft, peak_start
from variants import order_theft_meters, theft_meter_count


def choose_classes(meters, percent, rng):
    """Give class 0 to normal meters and class 1 to 12 to theft meters.

    The classes have equal shares. The first classes get the remaining meters.
    """
    count = theft_meter_count(meters, percent)
    number = np.full(12, count // 12)
    number[:count % 12] += 1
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


def make_event(kwh, first, length, theft_class, factor, rng):
    """Return one theft period with its reported readings."""
    true = kwh[first:first + length]
    start = peak_start(true)
    old_day = lowest_day(kwh[first - REPLAY_DAYS:first])
    reported = apply_theft(true, theft_class, factor, start, old_day, rng)
    return {
        "theft_class": theft_class, "class_name": CLASS_NAMES[theft_class],
        "first_day": first, "days": length,
        "factor": factor if theft_class in (1, 4, 6, 7, 8, 11) else None,
        "window_start_hour": start if theft_class in (2, 4, 11) else None,
        "drawn_factor": factor, "reported": reported.astype(np.float32),
        "has_effect": has_effect(true, reported),
    }


def is_flat(kwh):
    """Find a home that uses almost the same energy in each hour.

    The mean, the reverse and the replay of such days are the same as the true
    days. Thus, the classes 9, 10 and 12 have no effect in one or more years.
    """
    for year_start, year_end in split_years(len(kwh)):
        starts = possible_starts(kwh[year_start:year_end], max(THEFT_DAYS))
        for theft_class in (9, 10, 12):
            if not any(make_event(kwh, year_start + start, max(THEFT_DAYS), theft_class,
                                  1, None)["has_effect"] for start in starts):
                return True
    return False


def draw_event(kwh, year_start, year_end, length, theft_class, rng):
    """Draw start days until the theft has an effect."""
    starts = possible_starts(np.array(kwh[year_start:year_end]), length)
    while True:
        first_in_year = rng.choice(starts)
        factor = round(float(rng.uniform(*FACTOR)), 3)
        event = make_event(kwh, int(year_start + first_in_year), length,
                           theft_class, factor, rng)
        if event["has_effect"]:
            return event
        starts = starts[starts != first_in_year]     # try a different day


def add_theft(kwh, first_row, days, classes, rng):
    """Return the theft periods: one in each year of each theft meter."""
    events = []
    for meter in np.nonzero(classes)[0]:
        for year_start, year_end in split_years(int(days[meter])):
            length = int(rng.choice(THEFT_DAYS, p=THEFT_DAYS_SHARE))
            event = draw_event(kwh, int(first_row[meter]) + year_start,
                               int(first_row[meter]) + year_end, length,
                               int(classes[meter]), rng)
            events.append({"row": int(meter), "year_start": year_start,
                           "year_end": year_end, **event})
    return events


def change_classes(kwh, first_row, events, classes, rng):
    """Give the theft periods the classes of the other mix.

    A period keeps its days and its factor. We draw a different start day only
    if the new class has no effect on these days.
    """
    changed = []
    for event in events:
        meter, theft_class = event["row"], int(classes[event["row"]])
        if theft_class == event["theft_class"]:
            changed.append(event)
            continue
        new = make_event(kwh, event["first_day"], event["days"], theft_class,
                         event["drawn_factor"], rng)
        if not new["has_effect"]:
            new = draw_event(kwh, int(first_row[meter]) + event["year_start"],
                             int(first_row[meter]) + event["year_end"],
                             event["days"], theft_class, rng)
        changed.append({**event, **new})
    return changed


def write_profiles(path, kwh, filled, ids, owner, dates):
    """Write the true readings of all the meters."""
    with open(path, "wb") as file:
        for first in range(0, len(kwh), CHUNK):
            part = np.arange(first, min(first + CHUNK, len(kwh)))
            table = pl.DataFrame({"meter_id": ids[owner[part]], "date": dates[part]})
            table = table.hstack(pl.DataFrame(take_days(kwh, part), schema=HOURS))
            table = table.with_columns(pl.Series("hours_filled", filled[part]))
            table.write_csv(file, include_header=first == 0)


def write_variant(folder, events, classes, splits, kwh, filled, meters, owner, dates):
    """Write the four files of one variant."""
    folder.mkdir(parents=True, exist_ok=True)
    ids = meters["meter_id"].to_numpy()

    # Write the list of the meters.
    meters.with_columns(
        pl.Series("split", splits.tolist()),
        pl.Series("theft", (classes > 0).astype(int)),
        pl.Series("theft_class", classes),
    ).write_csv(folder / "meters.csv")

    # Write the list of the theft periods.
    names = ["row", "theft_class", "class_name", "first_day", "days", "factor",
             "window_start_hour"]
    table = pl.DataFrame([{name: event[name] for name in names} for event in events],
                         infer_schema_length=None)
    first = table["first_day"].to_numpy()
    last = first + table["days"].to_numpy() - 1
    table.select(
        pl.Series("meter_id", ids[table["row"].to_numpy()]),
        "theft_class", "class_name",
        pl.Series("start_date", dates[first]), pl.Series("end_date", dates[last]),
        "days", "factor", "window_start_hour",
    ).write_csv(folder / "theft_events.csv")

    # Write the reported readings and the true readings of the changed days.
    rows = np.concatenate([np.arange(event["first_day"],
                                     event["first_day"] + event["days"])
                           for event in events])
    reported = np.concatenate([event["reported"] for event in events])
    true = kwh[rows]
    changed = reported != true
    keep = changed.any(axis=1)
    rows, reported, true, changed = rows[keep], reported[keep], true[keep], changed[keep]
    days = pl.DataFrame({"meter_id": ids[owner[rows]], "date": dates[rows]})
    days.hstack(pl.DataFrame(true, schema=HOURS)).write_csv(
        folder / "true_readings_of_theft_days.csv")
    days.hstack(pl.DataFrame(reported, schema=HOURS)).with_columns(
        pl.Series("hours_filled", filled[rows]),
        pl.lit(1).alias("theft"),
        pl.Series("theft_class", classes[owner[rows]]),
    ).hstack(pl.DataFrame(changed.astype(np.uint8), schema=LABELS)).write_csv(
        folder / "theft_days.csv")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    name = parser.parse_args().name

    kwh, filled, meters = load_clean(name)
    days = meters["days"].to_numpy()
    first_row, owner, dates = list_days(meters)
    folder = dataset_folder(name)
    for part in ("standardized", "metadata"):
        (folder / part).mkdir(parents=True, exist_ok=True)

    # Make the reference variant first. It gives the split of each meter.
    rng = np.random.default_rng(SEED)
    reference = choose_classes(len(meters), REFERENCE[0], rng)
    splits = choose_splits(reference, rng)
    events = add_theft(kwh, first_row, days, reference, rng)

    # Add the theft meters of the higher rates.
    flat = np.array([is_flat(np.array(kwh[first:first + length]))
                     for first, length in zip(first_row, days)])
    print(name, flat.sum(), "homes with flat use", flush=True)
    rng = np.random.default_rng([SEED, 1])
    order, order_classes = order_theft_meters(reference, splits, flat, rng)
    all_classes = {}
    for mix in CLASS_WEIGHTS:
        all_classes[mix] = np.zeros(len(meters), dtype=int)
        all_classes[mix][order] = order_classes[mix]
    more = np.where(reference == 0, all_classes["uniform"], 0)
    events += add_theft(kwh, first_row, days, more, rng)
    events.sort(key=lambda event: event["first_day"])
    all_events = {"uniform": events}
    all_events["nonuniform"] = change_classes(
        kwh, first_row, events, all_classes["nonuniform"], rng)

    # A variant has the first theft meters of the sequence.
    for percent in RATES:
        selected = np.zeros(len(meters), dtype=bool)
        selected[order[:theft_meter_count(len(meters), percent)]] = True
        for mix in CLASS_WEIGHTS:
            chosen = [event for event in all_events[mix] if selected[event["row"]]]
            write_variant(variant_folder(name, percent, mix), chosen,
                          np.where(selected, all_classes[mix], 0), splits,
                          kwh, filled, meters, owner, dates)
            print(name, f"{percent}%", mix, selected.sum(), "theft meters,",
                  len(chosen), "theft periods", flush=True)

    meters.select("meter_id").with_columns(
        pl.Series("split", splits.tolist())
    ).write_csv(folder / "metadata" / "customer_splits.csv")
    write_profiles(folder / "standardized" / "load_profiles.csv", kwh, filled,
                   meters["meter_id"].to_numpy(), owner, dates)


if __name__ == "__main__":
    main()
