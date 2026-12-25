"""Join the true readings with the theft days of one variant.

Example:  python make_full_files.py fluvius --rate 5 --mix nonuniform
The script writes one file with all the meters and one file for each split.
"""

import argparse

import polars as pl

from settings import (CHUNK, CLASS_WEIGHTS, FOLDERS, FULL_FILES, HOURS, LABELS, RATES,
                      REFERENCE, SPLITS, dataset_folder, variant_folder)

TYPES = {name: pl.Float32 for name in HOURS} | {name: pl.UInt8 for name in LABELS}
TYPES |= {"hours_filled": pl.UInt8, "theft": pl.UInt8, "theft_class": pl.UInt8}


def add_variant_options(parser):
    """Let the user select a variant. The default is the reference variant."""
    parser.add_argument("--rate", type=int, choices=RATES, default=REFERENCE[0])
    parser.add_argument("--mix", choices=CLASS_WEIGHTS, default=REFERENCE[1])


def replace_theft_days(true, theft_days):
    """Return the table true with the reported readings and the labels."""
    normal = true.join(theft_days, on=["meter_id", "date"], how="anti")
    normal = normal.with_columns(
        pl.lit(0, pl.UInt8).alias(name) for name in ["theft", "theft_class", *LABELS])
    theft = theft_days.join(true, on=["meter_id", "date"], how="semi")
    return pl.concat([normal, theft.select(normal.columns)]).sort("meter_id", "date")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    add_variant_options(parser)
    options = parser.parse_args()
    folder = variant_folder(options.name, options.rate, options.mix)

    meters = pl.read_csv(folder / "meters.csv")
    theft_days = pl.read_csv(folder / "theft_days.csv", schema_overrides=TYPES)
    split_meters = {split: meters.filter(pl.col("split") == split) for split in SPLITS}
    paths = {name: folder / f"{name}.csv" for name in [FULL_FILES[options.name], *SPLITS]}
    files = {name: open(path, "wb") for name, path in paths.items()}

    profiles = dataset_folder(options.name) / "standardized" / "load_profiles.csv"
    batches = pl.scan_csv(profiles, schema_overrides=TYPES).collect_batches(
        chunk_size=CHUNK, maintain_order=True)
    has_header = set()
    for true in batches:
        table = replace_theft_days(true, theft_days)
        parts = {FULL_FILES[options.name]: table}
        for split, members in split_meters.items():
            parts[split] = table.join(members, on="meter_id", how="semi",
                                      maintain_order="left")
        for name, part in parts.items():
            if len(part):
                part.write_csv(files[name], include_header=name not in has_header)
                has_header.add(name)
    for file in files.values():
        file.close()
    print("The files are in", folder)


if __name__ == "__main__":
    main()
