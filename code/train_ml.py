"""Train a gradient boosting model to find the weeks with theft.

One example is one week of one meter.
Example:  python train_ml.py fluvius
"""

import argparse

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

from load_data import WEEKS, load_split
from make_full_files import add_variant_options
from results import save_results
from settings import FOLDERS, SEED, TRAIN_METERS, variant_folder

SMALL = 1e-3                   # kWh. It prevents a division by zero.


def make_features(kwh):
    """Compare each week with the usual week of the same meter and year."""
    x = kwh.reshape(len(kwh), WEEKS, 7, 24)
    profile = x.mean(axis=2)                                    # mean day
    usual = np.median(profile, axis=1, keepdims=True)           # usual mean day
    mean = profile.mean(axis=2, keepdims=True)
    usual_mean = usual.mean(axis=2, keepdims=True)
    spread = x.std(axis=2).mean(axis=2, keepdims=True)          # between the days
    changes = np.abs(np.diff(x, axis=3)).mean(axis=(2, 3))[..., None]
    features = np.concatenate([
        np.log((profile + SMALL) / (usual + SMALL)),            # change of each hour
        profile / (mean + SMALL),                               # shape of the day
        np.log((mean + SMALL) / (usual_mean + SMALL)),
        profile.max(axis=2, keepdims=True) / (mean + SMALL),
        profile.min(axis=2, keepdims=True) / (mean + SMALL),
        spread / (mean + SMALL),
        changes / (mean + SMALL),
        (x == 0).mean(axis=(2, 3))[..., None],
    ], axis=2)
    return features.reshape(len(kwh) * WEEKS, -1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    add_variant_options(parser)
    options = parser.parse_args()
    name = options.name
    folder = variant_folder(name, options.rate, options.mix)

    data = {}
    for split in ("train", "validation", "test"):
        kwh, classes = load_split(folder, split, TRAIN_METERS[name])
        data[split] = make_features(kwh), classes.reshape(-1)

    model = HistGradientBoostingClassifier(
        max_iter=300, learning_rate=0.05, l2_regularization=1.0,
        early_stopping=False, random_state=SEED)
    model.fit(data["train"][0], data["train"][1] > 0)
    scores = {split: model.predict_proba(data[split][0])[:, 1]
              for split in ("validation", "test")}
    save_results(options, "gradient_boosting", len(data["train"][1]),
                 data["validation"][1], scores["validation"],
                 data["test"][1], scores["test"])


if __name__ == "__main__":
    main()
