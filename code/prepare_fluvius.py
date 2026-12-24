"""Change the Fluvius 15-minute readings (Belgium, 2024) to hourly readings."""

import numpy as np
import polars as pl

from common import clean_and_save
from settings import PERIODS, RAW

FIRST_DAY, DAYS = PERIODS["fluvius"]


def read_file(path):
    """Return one row for each meter and hour."""
    table = pl.read_csv(path, columns=[
        "EAN_ID", "Datum_Startuur", "Volume_Afname_KWh",
        "Warmtepomp_Indicator", "Elektrisch_Voertuig_Indicator",
        "PV_Installatie_Indicator"])
    time = pl.col("Datum_Startuur")
    return table.group_by(
        pl.col("EAN_ID").alias("meter_id"),
        time.str.slice(0, 10).str.to_date().alias("date"),
        time.str.slice(11, 2).cast(pl.Int32).alias("hour"),
    ).agg(
        pl.col("Volume_Afname_KWh").sum().alias("kwh"),
        pl.len().alias("readings"),
        pl.col("Warmtepomp_Indicator").first().alias("heat_pump"),
        pl.col("Elektrisch_Voertuig_Indicator").first().alias("electric_vehicle"),
        pl.col("PV_Installatie_Indicator").first().alias("solar_panels"),
    )


def main():
    files = sorted((RAW / "Fluvius (Belgium)").glob("*/P6269*.csv"))
    hourly = pl.concat([read_file(path) for path in files])

    # The clock shows 02:00 two times on 27 October 2024.
    # That hour has eight readings, so use the mean of the two hours.
    hourly = hourly.with_columns(
        pl.when(pl.col("readings") == 8).then(pl.col("kwh") / 2)
        .when(pl.col("readings") == 4).then(pl.col("kwh"))
        .alias("kwh"))

    meters = hourly.select("meter_id", "heat_pump", "electric_vehicle",
                           "solar_panels").unique().sort("meter_id")
    day = (hourly["date"] - pl.Series([FIRST_DAY]).str.to_date()[0]).dt.total_days()

    # The hour 02:00 on 31 March 2024 does not exist. It stays empty here.
    kwh = np.full((len(meters), DAYS, 24), np.nan, dtype=np.float32)
    row = np.searchsorted(meters["meter_id"].to_numpy(), hourly["meter_id"].to_numpy())
    kwh[row, day.to_numpy(), hourly["hour"].to_numpy()] = (
        hourly["kwh"].cast(pl.Float32).fill_null(np.nan).to_numpy())

    clean_and_save("fluvius", [kwh], meters)


if __name__ == "__main__":
    main()
