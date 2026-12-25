"""Put one source, its variants and the code in one zip file for publication.

Example:  python make_zip.py fluvius
"""

import argparse
import zipfile
from pathlib import Path

from settings import FOLDERS, OUT, dataset_folder

ROOT = "SynElecTh"             # name of the folder in the zip file


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    name = parser.parse_args().name

    other_sources = {f"prepare_{other}.py" for other in FOLDERS if other != name}
    paths = [OUT / "README.md"]
    for folder in (OUT / "metadata", OUT / "code", dataset_folder(name)):
        paths += [path for path in sorted(folder.rglob("*"))
                  if path.is_file() and path.name not in other_sources
                  and not path.name.startswith(".") and path.suffix != ".pyc"]

    (OUT / "upload").mkdir(exist_ok=True)
    target = OUT / "upload" / f"{ROOT}_{FOLDERS[name]}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for path in paths:
            archive.write(path, Path(ROOT) / path.relative_to(OUT))
    with zipfile.ZipFile(target) as archive:
        if archive.testzip():
            raise SystemExit("The zip file is damaged.")
    print(target, round(target.stat().st_size / 1e9, 2), "GB")


if __name__ == "__main__":
    main()
