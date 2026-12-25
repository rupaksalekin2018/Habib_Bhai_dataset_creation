"""Do all the steps for one dataset, from the source files to the results.

Example:  python run.py fluvius
"""

import argparse
import subprocess
import sys
from pathlib import Path

from settings import FOLDERS

STEPS = [
    "check_sources.py",        # are all the source files here?
    "prepare_{name}.py",       # source files -> clean hourly readings
    "make_dataset.py",         # clean readings -> 16 variants with theft
    "make_full_files.py",      # full files of the reference variant
    "check_dataset.py",        # 17 checks of each variant
    "make_metadata.py",        # tables in the metadata folders
    "checksums.py",            # are the CSV files the same as the published files?
    "train_ml.py",             # test model 1
    "train_dl.py",             # test model 2
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    name = parser.parse_args().name
    code = Path(__file__).resolve().parent
    for number, step in enumerate(STEPS, start=1):
        script = step.format(name=name)
        print(f"\nStep {number} of {len(STEPS)}: {script}", flush=True)
        subprocess.run([sys.executable, script, name], cwd=code, check=True)


if __name__ == "__main__":
    main()
