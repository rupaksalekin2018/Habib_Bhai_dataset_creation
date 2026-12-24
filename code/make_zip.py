"""Put one finished dataset and its code in one zip file for publication.

Example:  python make_zip.py fluvius
"""

import argparse
import zipfile
from pathlib import Path

from settings import FOLDERS, OUT

CODE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    name = parser.parse_args().name
    folder = OUT / FOLDERS[name]

    files = {path: path.relative_to(OUT) for path in sorted(folder.rglob("*"))}
    other_datasets = {f"prepare_{other}.py" for other in FOLDERS if other != name}
    for path in sorted(CODE.iterdir()):
        if path.name not in other_datasets | {"make_zip.py"}:
            files[path] = Path(folder.name, "code", path.name)

    (OUT / "upload").mkdir(exist_ok=True)
    target = OUT / "upload" / f"{folder.name}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=1) as archive:
        for path, place in files.items():
            if path.is_file() and not path.name.startswith("."):
                archive.write(path, place)
    with zipfile.ZipFile(target) as archive:
        if archive.testzip():
            raise SystemExit("The zip file is damaged.")
    print(target, round(target.stat().st_size / 1e9, 2), "GB")


if __name__ == "__main__":
    main()
