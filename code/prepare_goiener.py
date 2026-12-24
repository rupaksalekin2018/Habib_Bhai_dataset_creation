"""Collect the GoiEner hourly readings (Spain, November 2014 to June 2022)."""

import tarfile

import numpy as np
import polars as pl
import zstandard

from common import clean_and_save
from settings import PERIODS, RAW

FIRST_DAY, DAYS = PERIODS["goiener"]
FOLDER = RAW / "GoiEner (Spain)"
FILES = ["imp-pre.tzst", "imp-in.tzst", "imp-post.tzst"]
BLOCK_SIZE = 500               # meters


def read_households():
    """Return the meters that the source lists as homes (CNAE code 98)."""
    table = pl.read_csv(FOLDER / "metadata.csv", infer_schema_length=0)
    return table.filter(pl.col("cnae").str.starts_with("98")).select(
        pl.col("user").alias("source_id"),
        pl.col("contracted_tariff").alias("tariff"),
        pl.col("p1").cast(pl.Float64).alias("contract_power_kw"),
    ).unique("source_id").sort("source_id")


def read_meter(data):
    """Return the hour numbers and the measured readings of one meter."""
    table = pl.read_csv(data, schema_overrides={"kWh": pl.Float64}).with_columns(
        pl.col("timestamp").str.to_datetime("%Y-%m-%d %H:%M:%S"))
    first = pl.lit(FIRST_DAY).str.to_datetime("%Y-%m-%d")

    # The source gives the end of each hour. Subtract one hour to get the start.
    table = table.with_columns(
        ((pl.col("timestamp") - first).dt.total_hours() - 1).alias("position"))

    # Keep the measured values. The source marks its own estimates with imputed > 0.
    table = table.filter(
        pl.col("position").is_between(0, DAYS * 24 - 1)
        & (pl.col("imputed") == 0) & (pl.col("kWh") >= 0))
    return (table["position"].cast(pl.Int32).to_numpy(),
            table["kWh"].cast(pl.Float32).to_numpy())


def read_archive(file_name, names, found):
    """Add the readings of one source file to the list of each meter."""
    with open(FOLDER / file_name, "rb") as file:
        stream = zstandard.ZstdDecompressor().stream_reader(file)
        with tarfile.open(fileobj=stream, mode="r|") as archive:
            for member in archive:
                name = member.name.split("/")[-1].removesuffix(".csv")
                if name in names:
                    data = archive.extractfile(member).read()
                    found.setdefault(name, []).append(read_meter(data))


def join_parts(found, names):
    """Put the readings of each meter in one array, 500 meters at a time."""
    for first in range(0, len(names), BLOCK_SIZE):
        group = names[first:first + BLOCK_SIZE]
        block = np.full((len(group), DAYS * 24), np.nan, dtype=np.float32)
        for row, name in enumerate(group):
            for position, kwh in found[name]:
                block[row, position] = kwh
        yield block.reshape(len(group), DAYS, 24)


def main():
    households = read_households()
    names = set(households["source_id"])
    found = {}
    for file_name in FILES:
        read_archive(file_name, names, found)

    # Give each meter a short number. The long source code stays in source_id.
    meters = households.filter(pl.col("source_id").is_in(list(found)))
    blocks = join_parts(found, meters["source_id"].to_list())
    clean_and_save("goiener", blocks, meters.with_row_index("meter_id", offset=1),
                   remove_lights=True)


if __name__ == "__main__":
    main()
