"""Functions that all three datasets use."""

import hashlib

import numpy as np
import polars as pl

from settings import (MIN_ACTIVE_DAY_SHARE, MIN_DAY_KWH, MIN_MEASURED_SHARE,
                      WORK)


def fill_gaps(kwh):
    """Fill empty hours with the same hour and weekday of the nearest week."""
    filled = kwh.copy()
    days = kwh.shape[1]
    for weeks in range(1, days // 7 + 1):
        for shift in (7 * weeks, -7 * weeks):
            meter, day, hour = np.nonzero(np.isnan(filled))
            if len(meter) == 0:
                return filled
            source_day = day - shift
            inside = (source_day >= 0) & (source_day < days)
            meter, day, hour = meter[inside], day[inside], hour[inside]
            filled[meter, day, hour] = kwh[meter, source_day[inside], hour]
    return filled


def first_copies(block, seen):
    """Return True for each meter whose readings are not in an earlier meter."""
    new = np.zeros(len(block), dtype=bool)
    for row, meter in enumerate(block):
        code = hashlib.md5(meter.tobytes()).digest()
        new[row] = code not in seen
        seen.add(code)
    return new


def is_light(block):
    """Find street lights: no use from 11:00 to 15:00 on most days."""
    no_use = (block[:, :, 11:15] == 0).all(axis=2)
    return no_use.mean(axis=1) > 0.9


def clean_and_save(name, blocks, meters, remove_lights=False):
    """Select the good meters, fill the small gaps and save the result.

    blocks gives arrays with the shape (meters, days, 24). An empty hour is NaN.
    meters is a table with one row for each meter, in the same order.
    remove_lights must be False if the homes have solar panels, because such
    homes can also have no use from the grid during the day.
    """
    source_meters = 0
    enough_data = 0
    regular_use = 0
    homes = 0
    seen = set()
    keep, clean, gap_counts = [], [], []
    for block in blocks:
        gaps = np.isnan(block)
        complete = gaps.mean(axis=(1, 2)) <= 1 - MIN_MEASURED_SHARE
        rows = np.nonzero(complete)[0]
        enough_data += len(rows)
        block = np.round(fill_gaps(block[rows]), 3)
        active_days = (block.sum(axis=2) >= MIN_DAY_KWH).mean(axis=1)
        active = active_days >= MIN_ACTIVE_DAY_SHARE

        rows, block = rows[active], block[active]
        regular_use += len(rows)
        if remove_lights:
            home = ~is_light(block)
            rows, block = rows[home], block[home]
        homes += len(rows)

        # The same home can be in the source two times. Keep the first copy.
        new = first_copies(block, seen)
        keep.append(source_meters + rows[new])
        clean.append(block[new])
        gap_counts.append(gaps[rows[new]].sum(axis=2).astype(np.uint8))
        source_meters += len(gaps)

    # Write the blocks one after the other to use less memory.
    folder = WORK / name
    folder.mkdir(parents=True, exist_ok=True)
    keep = np.concatenate(keep)
    output = np.lib.format.open_memmap(
        folder / "kwh.npy", mode="w+", dtype=np.float32,
        shape=(len(keep), *clean[0].shape[1:]))
    first = 0
    for block in clean:
        output[first:first + len(block)] = block
        first += len(block)
    output.flush()
    np.save(folder / "hours_filled.npy", np.concatenate(gap_counts))
    meters[keep].write_csv(folder / "meters.csv")

    selection = pl.DataFrame({
        "step": ["home meters in the source",
                 "meters with enough measured hours",
                 "meters with regular use",
                 "meters that are not street lights",
                 "meters without copies (final)"],
        "meters": [source_meters, enough_data, regular_use, homes,
                   len(keep)],
    })
    selection.write_csv(folder / "selection.csv")
    print(selection)
