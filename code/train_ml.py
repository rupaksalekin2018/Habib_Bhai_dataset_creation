"""Train a gradient boosting model to find the years with theft.

One example is one year of one meter.
Example:  python train_ml.py fluvius
"""

import argparse

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from load_data import load_split
from results import save_results
from settings import FOLDERS, SEED, dataset_folder


def make_features(kwh):
    """Describe each week of a year with five numbers, then sort the weeks."""
    weeks = kwh.shape[1] // 7
    x = kwh[:, :weeks * 7].reshape(len(kwh), weeks, 7, 24)
    mean_day = x.mean(axis=2)
    mean = mean_day.mean(axis=2)
    small = 1e-6
    weekly = np.stack([
        mean / (np.median(mean, axis=1, keepdims=True) + small),
        mean_day.max(axis=2) / (mean + small),
        mean_day.min(axis=2) / (mean + small),
        (x == 0).mean(axis=(2, 3)),
        x.std(axis=2).mean(axis=2) / (mean + small),
    ], axis=2)
    in_order = weekly.reshape(len(kwh), -1)
    sorted_weeks = np.sort(weekly, axis=1).reshape(len(kwh), -1)
    return np.concatenate([in_order, sorted_weeks], axis=1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    parser.add_argument("--meters", type=int, help="largest number of training meters")
    options = parser.parse_args()
    folder = dataset_folder(options.name)

    data = {}
    for split in ("train", "validation", "test"):
        kwh, classes = load_split(folder, split, options.meters)
        data[split] = make_features(kwh), classes

    model = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.05, class_weight="balanced",
        early_stopping=False, random_state=SEED)
    model.fit(data["train"][0], data["train"][1] > 0)
    scores = {split: model.predict_proba(data[split][0])[:, 1]
              for split in ("validation", "test")}
    save_results(folder, "gradient_boosting", len(data["train"][1]),
                 data["validation"][1], scores["validation"],
                 data["test"][1], scores["test"])


if __name__ == "__main__":
    main()
