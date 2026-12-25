"""Compare the CSV files of a dataset with the published checksums.

Two files with the same checksum are identical.
Example:  python checksums.py fluvius
Use --save only to publish a new version of the dataset.
"""

import argparse
import hashlib

import polars as pl

from settings import FOLDERS, dataset_folder


def file_checksum(path, method="sha256"):
    with open(path, "rb") as file:
        return hashlib.file_digest(file, method).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    parser.add_argument("--save", action="store_true")
    options = parser.parse_args()
    folder = dataset_folder(options.name)
    published = folder / "quality_report" / "checksums.csv"

    paths = [path for part in ("standardized", "variants")
             for path in sorted((folder / part).rglob("*.csv"))
             if not path.name.startswith(".")]
    found = {path.relative_to(folder).as_posix(): file_checksum(path) for path in paths}
    if options.save:
        pl.DataFrame({"file": list(found), "sha256": list(found.values())}
                     ).write_csv(published)
        print("Saved", published)
        return

    expected = dict(pl.read_csv(published).iter_rows())
    different = [name for name in expected if found.get(name) != expected[name]]
    for name in expected:
        print(f"{name}: {'DIFFERENT' if name in different else 'identical'}")
    if different:
        raise SystemExit("The files are not the same as the published files.")
    print(len(expected), "files are identical to the published files.")


if __name__ == "__main__":
    main()
