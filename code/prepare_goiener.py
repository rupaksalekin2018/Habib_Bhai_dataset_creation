"""Collect the GoiEner hourly readings (Spain, June 2021 to May 2022)."""

import tarfile

import numpy as np
import polars as pl
import zstandard

from common import clean_and_save
from settings import PERIODS, RAW

FIRST_DAY, DAYS = PERIODS["goiener"]
FOLDER = RAW / "GoiEner (Spain)"


def read_households():
    """Return the meters that the source lists as homes (CNAE code 98)."""
    table = pl.read_csv(FOLDER / "metadata.csv", infer_schema_length=0)
    return table.filter(pl.col("cnae").str.starts_with("98")).select(
        pl.col("user").alias("source_id"),
        pl.col("contracted_tariff").alias("tariff"),
        pl.col("p1").cast(pl.Float64).alias("contract_power_kw"),
    ).unique("source_id").sort("source_id")


def read_meter(data):
    """Return the readings of one meter as a (days, 24) array."""
    table = pl.read_csv(data, schema_overrides={"kWh": pl.Float64}).with_columns(
        pl.col("timestamp").str.to_datetime("%Y-%m-%d %H:%M:%S"))
    first = pl.lit(FIRST_DAY).str.to_datetime("%Y-%m-%d")
    table = table.with_columns(
        (pl.col("timestamp") - first).dt.total_hours().alias("position"))

    # Keep the measured values. The source marks its own estimates with imputed > 0.
    table = table.filter(
        pl.col("position").is_between(0, DAYS * 24 - 1)
        & (pl.col("imputed") == 0) & (pl.col("kWh") >= 0))
    kwh = np.full(DAYS * 24, np.nan, dtype=np.float32)
    kwh[table["position"].to_numpy()] = table["kWh"].to_numpy()
    return kwh.reshape(DAYS, 24)


def main():
    households = read_households()
    names = set(households["source_id"])
    found = {}
    with open(FOLDER / "imp-post.tzst", "rb") as file:
        stream = zstandard.ZstdDecompressor().stream_reader(file)
        with tarfile.open(fileobj=stream, mode="r|") as archive:
            for member in archive:
                name = member.name.split("/")[-1].removesuffix(".csv")
                if name in names:
                    found[name] = read_meter(archive.extractfile(member).read())

    # Give each meter a short number. The long source code stays in source_id.
    meters = households.filter(pl.col("source_id").is_in(list(found)))
    kwh = np.stack([found[name] for name in meters["source_id"]])
    clean_and_save("goiener", [kwh], meters.with_row_index("meter_id", offset=1),
                   remove_lights=True)


if __name__ == "__main__":
    main()
