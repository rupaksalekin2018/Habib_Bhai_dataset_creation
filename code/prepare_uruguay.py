"""Change the ECD-UY 15-minute readings (Uruguay) to hourly readings.

The period is January 2019 to November 2020.
"""

import calendar
import tarfile
from multiprocessing import Pool

import numpy as np
import polars as pl

from common import clean_and_save
from settings import PERIODS, RAW, WORK

MONTHS = [(2019, m) for m in range(1, 13)] + [(2020, m) for m in range(1, 12)]
HOME_TARIFFS = ["TRS", "TRD", "TRT", "TCB", "TCBD", "TCBT"]
UTC_OFFSET = -3 * 3600          # Uruguay is three hours behind UTC all year
QUARTER = 15 * 60               # seconds
BLOCK_SIZE = 200_000_000        # bytes of text to read at one time


def read_blocks(file):
    """Give the text of a large file in blocks of full lines."""
    file.readline()             # skip the heading
    rest = b""
    while block := file.read(BLOCK_SIZE):
        cut = block.rfind(b"\n") + 1
        yield rest + block[:cut]
        rest = block[cut:]
    if rest:
        yield rest


def read_month(year_month):
    """Add the readings of each hour and save the month as two arrays.

    The source time is the end of the 15 minutes. Thus, the first reading of a
    month belongs to the last hour of the month before. Column 0 has that hour.
    """
    year, month = year_month
    days = calendar.monthrange(year, month)[1]
    customers = pl.read_csv(RAW / "Customers" / "customers.csv")["customer_id"]
    size = (customers.max() + 1, days * 24 + 1)
    total = np.zeros(size, dtype=np.float32)
    readings = np.zeros(size, dtype=np.uint8)
    month_start = calendar.timegm((year, month, 1, 0, 0, 0))

    path = RAW / "Household" / f"consumption_data_{year}{month:02d}.csv.tar.gz"
    with tarfile.open(path, "r|gz") as archive:
        file = archive.extractfile(archive.next())
        for text in read_blocks(file):
            table = pl.read_csv(text, has_header=False,
                                new_columns=["time", "id", "kwh"],
                                schema_overrides=[pl.Int64, pl.Int32, pl.Float32])
            start = pl.col("time") - QUARTER + UTC_OFFSET
            hour = (start - month_start) // 3600 + 1
            table = table.with_columns(hour.alias("hour")).filter(
                pl.col("hour").is_between(0, days * 24)
                & pl.col("kwh").is_finite() & (pl.col("kwh") >= 0)
                & (pl.col("id") < size[0]))
            table = table.group_by("id", "hour").agg(pl.col("kwh").sum(), pl.len())
            place = (table["id"].to_numpy(), table["hour"].to_numpy())
            total[place] += table["kwh"].to_numpy()
            readings[place] += table["len"].to_numpy().astype(np.uint8)

    np.save(WORK / "uruguay" / f"{year}{month:02d}_kwh.npy", total)
    np.save(WORK / "uruguay" / f"{year}{month:02d}_readings.npy", readings)
    print(year, month, "done", flush=True)


def join_months(ids):
    """Join the months for 2000 meters at a time."""
    hours = PERIODS["uruguay"][1] * 24
    months = []
    for year, month in MONTHS:
        path = f"{WORK}/uruguay/{year}{month:02d}"
        months.append((np.load(f"{path}_kwh.npy", mmap_mode="r"),
                       np.load(f"{path}_readings.npy", mmap_mode="r")))
    for first in range(0, len(ids), 2000):
        rows = ids[first:first + 2000]
        total = np.zeros((len(rows), hours + 1), dtype=np.float32)
        readings = np.zeros((len(rows), hours + 1), dtype=np.uint8)
        start = 0
        for month_total, month_readings in months:
            end = start + month_total.shape[1]
            total[:, start:end] += month_total[rows]
            readings[:, start:end] += month_readings[rows]
            start = end - 1

        # An hour is good only if it has all four readings.
        total[readings != 4] = np.nan
        yield total[:, 1:].reshape(len(rows), -1, 24)


def main():
    (WORK / "uruguay").mkdir(parents=True, exist_ok=True)
    with Pool(3) as pool:
        pool.map(read_month, MONTHS, chunksize=1)

    customers = pl.read_csv(RAW / "Customers" / "customers.csv").filter(
        pl.col("tariff").is_in(HOME_TARIFFS)).sort("customer_id")
    meters = customers.select(
        pl.col("customer_id").alias("meter_id"), "tariff",
        (pl.col("power") / 1000).alias("contract_power_kw"))
    clean_and_save("uruguay", join_months(meters["meter_id"].to_numpy()), meters,
                   remove_lights=True)

    # Delete the temporary files of the months.
    for path in (WORK / "uruguay").glob("20*_*.npy"):
        path.unlink()


if __name__ == "__main__":
    main()
