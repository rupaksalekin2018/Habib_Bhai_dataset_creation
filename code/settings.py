"""Paths and settings. Change the values here before you run the scripts."""

from pathlib import Path

# Folder with the source files. Change it if your files are in a different place.
RAW = Path(__file__).resolve().parents[2]

OUT = Path(__file__).resolve().parents[1]      # folder that holds the code folder
WORK = OUT / "work"                            # folder for temporary arrays

FOLDERS = {"fluvius": "Fluvius_Belgium", "goiener": "GoiEner_Spain",
           "uruguay": "ECD_UY_Uruguay"}

# Name of the CSV file with all meters.
FULL_FILES = {"fluvius": "belgium", "goiener": "spain", "uruguay": "uruguay"}

SEED = 2026
HOURS = [f"h{hour:02d}" for hour in range(24)]    # columns with the readings
LABELS = [f"y{hour:02d}" for hour in range(24)]   # columns with the hourly labels
CHUNK = 365_000                # days that we read or write at one time

# First day and number of days of each source. We use all of them.
PERIODS = {
    "fluvius": ("2024-01-01", 366),
    "goiener": ("2014-11-02", 2775),
    "uruguay": ("2019-01-01", 700),
}
YEAR = 365                     # days in one year of a meter

# The record of a meter is its longest part without a long gap.
LONG_GAP = 7                   # days in sequence without a complete day

# A meter stays in the dataset only if its record obeys these rules.
MIN_DAYS = YEAR                # length of the record
MIN_MEASURED_SHARE = 0.99      # share of hours with a measured value
MIN_ACTIVE_DAY_SHARE = 0.90    # share of days with at least MIN_DAY_KWH
MIN_DAY_KWH = 0.2

# Theft settings.
RATES = (1, 2, 5, 10, 15, 20, 25, 30)   # percent of the meters with theft
REFERENCE = (10, "uniform")    # the variant that we made first

# Share of each class (1 to 12) in the theft meters. The nonuniform shares are
# our assumption. We found no study that gives the shares of these classes.
CLASS_WEIGHTS = {
    "uniform": (1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1),
    "nonuniform": (20, 14, 13, 12, 5, 8, 7, 6, 4, 3, 5, 3),
}

THEFT_DAYS = (7, 15, 30)       # possible lengths of a theft period
THEFT_DAYS_SHARE = (0.40, 0.35, 0.25)   # probability of each length
FACTOR = (0.2, 0.8)            # range of the reduction factor
MIN_CHANGED_DAY_SHARE = 0.5    # share of the theft days with changed readings
MIN_CHANGE = 0.01              # changed energy as a share of the true energy
PEAK_HOURS = 4                 # length of the peak window
REPLAY_DAYS = 30               # days before the theft that a replay can copy

# Settings of the two test models.
TRAIN_METERS = {"fluvius": None, "goiener": None, "uruguay": 10_000}   # None: all meters
EPOCHS = {"fluvius": 30, "goiener": 15, "uruguay": 15}

# Share of meters in each split.
SPLITS = {"train": 0.70, "validation": 0.15, "test": 0.15}


def dataset_folder(name):
    """Return the folder of one source."""
    return OUT / "sources" / FOLDERS[name]


def variant_folder(name, percent, mix):
    """Return the folder of one variant, for example fraud_05pct/uniform."""
    return dataset_folder(name) / "variants" / f"fraud_{percent:02d}pct" / mix
