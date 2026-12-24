"""Read a finished dataset as arrays for training."""

import numpy as np
import polars as pl

from settings import HOURS, SEED


def load_split(folder, split, max_meters=None):
    """Return the readings (meters, days, 24) and the class of each meter."""
    meters = pl.read_csv(folder / "data" / "meters.csv").filter(pl.col("split") == split)
    if max_meters and max_meters < len(meters):
        meters = meters.sample(max_meters, seed=SEED).sort("meter_id")

    types = {name: pl.Float32 for name in HOURS}
    table = pl.scan_csv(folder / "data" / f"{split}.csv", schema_overrides=types)
    table = table.filter(pl.col("meter_id").is_in(meters["meter_id"].to_list()))
    table = table.select("meter_id", "date", *HOURS).collect()
    table = table.sort("meter_id", "date")
    readings = table.select(HOURS).to_numpy()
    return (readings.reshape(len(meters), -1, 24).astype(np.float32),
            meters["theft_class"].to_numpy())
