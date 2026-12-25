"""Write the tables that describe the sources, the classes and the variants.

Example:  python make_metadata.py fluvius
Run it after check_dataset.py. It reads the results of the checks.
"""

import argparse

import polars as pl

from settings import (CLASS_WEIGHTS, FACTOR, FOLDERS, FULL_FILES, LONG_GAP,
                      MIN_ACTIVE_DAY_SHARE, MIN_CHANGE, MIN_CHANGED_DAY_SHARE,
                      MIN_DAY_KWH, MIN_DAYS, MIN_MEASURED_SHARE, OUT, PEAK_HOURS,
                      RATES, REPLAY_DAYS, SEED, SPLITS, THEFT_DAYS, THEFT_DAYS_SHARE,
                      dataset_folder)
from theft_models import CLASS_NAMES

SOURCES = {
    "fluvius": {
        "country": "Belgium", "provider": "Fluvius",
        "source_link": "https://opendata.fluvius.be/explore/dataset/1_50-verbruiks"
                       "profielen-dm-elek-kwartierwaarden-voor-een-volledig-jaar/",
        "source_licence": "Fluvius open data licence", "licence": "CC BY 4.0"},
    "goiener": {
        "country": "Spain", "provider": "GoiEner",
        "source_link": "https://doi.org/10.5281/zenodo.7362094",
        "source_licence": "CC BY-SA", "licence": "CC BY-SA 4.0"},
    "uruguay": {
        "country": "Uruguay", "provider": "UTE (ECD-UY)",
        "source_link": "https://doi.org/10.6084/m9.figshare.c.5428608.v1",
        "source_licence": "CC0", "licence": "CC BY 4.0"},
}

# Equation, and the effect on the energy of the day.
EQUATIONS = {
    1: ("y(t) = a x(t)", "lower"),
    2: ("y(t) = 0 in W", "lower"),
    3: ("y(t) = a(t) x(t)", "lower"),
    4: ("y(t) = a x(t) in W", "lower"),
    5: ("y(t) = a(t) mean(x)", "lower"),
    6: ("y(t) = min(x(t), a max(x))", "lower"),
    7: ("y(t) = max(x(t) - a mean(x), 0)", "lower"),
    8: ("y(t) = (1 - (1 - a) t / 23) x(t)", "lower"),
    9: ("y(t) = mean(x)", "same"),
    10: ("y(t) = x(23 - t)", "same"),
    11: ("y(t) = a x(t) in W; the other hours get equal parts of the rest", "same"),
    12: ("y(t) = reading in hour t of the lowest day in the 30 days before", "lower"),
}


def write_config(name):
    """Write the settings of one source."""
    config = {
        "name": FOLDERS[name], **SOURCES[name],
        "full_file": f"{FULL_FILES[name]}.csv", "unit": "kWh for each hour",
        "seed": SEED, "minimum_record_days": MIN_DAYS, "long_gap_days": LONG_GAP,
        "minimum_measured_share": MIN_MEASURED_SHARE,
        "minimum_active_day_share": MIN_ACTIVE_DAY_SHARE,
        "minimum_day_kwh": MIN_DAY_KWH, "rates_percent": list(RATES),
        "mixes": list(CLASS_WEIGHTS), "theft_days": list(THEFT_DAYS),
        "theft_days_probability": list(THEFT_DAYS_SHARE),
        "reduction_factor": list(FACTOR), "peak_window_hours": PEAK_HOURS,
        "days_before_theft": REPLAY_DAYS,
        "minimum_changed_day_share": MIN_CHANGED_DAY_SHARE,
        "minimum_changed_energy_share": MIN_CHANGE,
        "split_shares": list(SPLITS.values()),
    }
    lines = []
    for key, value in config.items():
        if isinstance(value, list):
            value = "[" + ", ".join(map(str, value)) + "]"
        elif isinstance(value, str):
            value = f'"{value}"'
        lines.append(f"{key}: {value}\n")
    path = dataset_folder(name) / "metadata" / "source_config.yaml"
    path.write_text("".join(lines), encoding="utf-8")


def catalog_row(name):
    """Return the line of one source in the catalogue."""
    size = dict(pl.read_csv(dataset_folder(name) / "quality_report" / "size.csv",
                            schema_overrides={"value": pl.String}).iter_rows())
    return {"folder": FOLDERS[name], **SOURCES[name],
            "meters": int(float(size["meters"])),
            "meter_days": int(float(size["meter-days"])),
            "hourly_readings": int(float(size["hourly readings"])),
            "shortest_record_days": int(float(size["shortest record in days"])),
            "longest_record_days": int(float(size["longest record in days"]))}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    write_config(parser.parse_args().name)

    metadata = OUT / "metadata"
    metadata.mkdir(exist_ok=True)
    pl.DataFrame({
        "theft_class": list(EQUATIONS),
        "class_name": [CLASS_NAMES[c] for c in EQUATIONS],
        "equation": [equation for equation, energy in EQUATIONS.values()],
        "reported_daily_energy": [energy for equation, energy in EQUATIONS.values()],
    }).write_csv(metadata / "class_definitions.csv")
    weights = pl.DataFrame({"theft_class": list(EQUATIONS)})
    weights.with_columns(
        pl.Series(f"{mix}_percent", [round(100 * w / sum(shares), 3) for w in shares])
        for mix, shares in CLASS_WEIGHTS.items()
    ).write_csv(metadata / "fraud_class_weights.csv")

    # The two tables below have a source only if its files are here.
    ready = [name for name in FOLDERS
             if (dataset_folder(name) / "metadata" / "variant_summary.csv").exists()]
    pl.DataFrame([catalog_row(name) for name in ready]).write_csv(
        metadata / "source_catalog.csv")
    pl.concat([
        pl.read_csv(dataset_folder(name) / "metadata" / "variant_summary.csv",
                    infer_schema=False)
        .select(pl.lit(FOLDERS[name]).alias("source"), pl.all())
        for name in ready
    ]).write_csv(metadata / "benchmark_summary.csv")


if __name__ == "__main__":
    main()
