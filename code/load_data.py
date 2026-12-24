"""Read a finished dataset as arrays for training."""

import numpy as np
import polars as pl

from settings import HOURS, SEED, YEAR

WEEKS = 52                     # weeks that we use in each year


def load_split(folder, split, max_meters=None):
    """Return the readings (years, 364, 24) and the class of each week (years, 52).

    We cut the record of each meter into full years of 365 days. We use the
    first 52 weeks of each year. We do not use the remaining days.
    The class of a week is the median of its seven daily classes. Thus, a week
    has theft if four or more of its days have theft.
    """
    meters = pl.read_csv(folder / "data" / "meters.csv")
    meters = meters.filter(pl.col("split") == split)
    if max_meters and max_meters < len(meters):
        meters = meters.sample(max_meters, seed=SEED).sort("meter_id")

    types = {name: pl.Float32 for name in HOURS}
    table = pl.scan_csv(folder / "data" / f"{split}.csv", schema_overrides=types)
    table = table.filter(pl.col("meter_id").is_in(meters["meter_id"].to_list()))
    table = table.select("meter_id", "date", "theft_class", *HOURS).collect()
    table = table.sort("meter_id", "date")

    # Keep the days that are in the first 52 weeks of a full year.
    day = pl.int_range(pl.len()).over("meter_id")
    days = pl.len().over("meter_id")
    table = table.filter((day < days // YEAR * YEAR) & (day % YEAR < WEEKS * 7))
    readings = table.select(HOURS).to_numpy().reshape(-1, WEEKS * 7, 24)
    classes = table["theft_class"].to_numpy().reshape(-1, WEEKS, 7)
    return readings.astype(np.float32), np.median(classes, axis=2).astype(np.uint8)
