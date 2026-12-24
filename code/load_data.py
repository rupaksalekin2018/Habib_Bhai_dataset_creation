"""Read a finished dataset as arrays for training."""

import numpy as np
import polars as pl

from settings import HOURS, SEED, YEAR


def load_split(folder, split, max_meters=None):
    """Return the readings (years, 365, 24) and the class of each year.

    We cut the record of each meter into full years of 365 days. We do not use
    the remaining days. A year has class 0 if it has no day with theft.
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

    # Keep the days that are in a full year.
    day = pl.int_range(pl.len()).over("meter_id")
    days = pl.len().over("meter_id")
    table = table.filter(day < days // YEAR * YEAR)
    readings = table.select(HOURS).to_numpy().reshape(-1, YEAR, 24)
    classes = table["theft_class"].to_numpy().reshape(-1, YEAR).max(axis=1)
    return readings.astype(np.float32), classes
