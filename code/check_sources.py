"""Find the source files that are missing or different.

The file sources.csv gives the download page and the MD5 checksum of each file.
Example:  python check_sources.py fluvius
"""

import argparse
from pathlib import Path

import polars as pl

from checksums import file_checksum
from settings import FOLDERS, RAW


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    name = parser.parse_args().name

    sources = pl.read_csv(Path(__file__).parent / "sources.csv")
    problems = 0
    for source in sources.filter(pl.col("dataset") == name).iter_rows(named=True):
        path = RAW / source["file"]
        if not path.exists():
            problems += 1
            print(f"MISSING    {path}\n           Get it from {source['download']}")
        elif file_checksum(path, "md5") != source["md5"]:
            problems += 1
            print(f"DIFFERENT  {path}\n           Get it again from {source['download']}")
        else:
            print(f"correct    {source['file']}", flush=True)
    if problems:
        raise SystemExit(f"{problems} source files are missing or different.")


if __name__ == "__main__":
    main()
