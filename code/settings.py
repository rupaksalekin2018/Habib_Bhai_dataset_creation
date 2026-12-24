"""Paths and settings. Change the values here before you run the scripts."""

from pathlib import Path

RAW = Path(__file__).resolve().parents[2]      # folder that holds the source files
OUT = Path(__file__).resolve().parents[1]      # folder that holds the code folder
WORK = OUT / "work"                            # folder for temporary arrays

FOLDERS = {"fluvius": "Fluvius_Belgium", "goiener": "GoiEner_Spain",
           "uruguay": "ECD_UY_Uruguay"}

SEED = 2026
HOURS = [f"h{hour:02d}" for hour in range(24)]

# First day and number of days for each dataset.
PERIODS = {
    "fluvius": ("2024-01-01", 366),
    "goiener": ("2021-06-01", 365),
    "uruguay": ("2019-10-01", 366),
}

# A meter stays in the dataset only if it obeys these two rules.
MIN_MEASURED_SHARE = 0.99      # share of hours with a measured value
MIN_ACTIVE_DAY_SHARE = 0.90    # share of days with at least MIN_DAY_KWH
MIN_DAY_KWH = 0.2

# Theft settings.
THEFT_RATE = 0.10              # share of meters with theft
THEFT_DAYS = (30, 180)         # shortest and longest theft period, in days
FACTOR = (0.2, 0.8)            # range of the reduction factor
PEAK_HOURS = 4                 # length of the peak window
REPLAY_DAYS = 30               # days before the theft that a replay can copy

# Share of meters in each split.
SPLITS = {"train": 0.70, "validation": 0.15, "test": 0.15}


def dataset_folder(name):
    """Return the folder of a finished dataset."""
    if (OUT / "data").exists():     # the code is inside the published dataset
        return OUT
    return OUT / FOLDERS[name]
