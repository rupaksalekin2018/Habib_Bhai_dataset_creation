"""Calculate and save the test results of a model."""

import numpy as np
import polars as pl
from sklearn.metrics import (average_precision_score, f1_score,
                             precision_recall_curve, precision_score,
                             recall_score, roc_auc_score)

from settings import REFERENCE, dataset_folder
from theft_models import CLASS_NAMES


def best_threshold(theft, score):
    """Return the threshold with the best F1 score."""
    precision, recall, thresholds = precision_recall_curve(theft, score)
    f1 = 2 * precision * recall / np.maximum(precision + recall, 1e-9)
    return thresholds[np.argmax(f1[:-1])]


def save_results(options, model, train_weeks, validation_class, validation_score,
                 test_class, test_score):
    # The validation split sets the threshold. The test split gives the results.
    threshold = best_threshold(validation_class > 0, validation_score)
    theft = test_class > 0
    found = test_score >= threshold
    values = {
        "training weeks": train_weeks,
        "test weeks": len(theft),
        "test weeks with theft": int(theft.sum()),
        "ROC AUC": roc_auc_score(theft, test_score),
        "average precision": average_precision_score(theft, test_score),
        "F1": f1_score(theft, found),
        "precision": precision_score(theft, found),
        "recall": recall_score(theft, found),
    }
    for theft_class in np.unique(test_class[theft]):
        name = f"recall of class {theft_class}: {CLASS_NAMES[theft_class]}"
        values[name] = found[test_class == theft_class].mean()

    table = pl.DataFrame({"measure": list(values),
                          "value": [round(float(v), 3) for v in values.values()]})
    output = dataset_folder(options.name) / "baseline_results"
    if (options.rate, options.mix) != REFERENCE:
        output = output / f"fraud_{options.rate:02d}pct_{options.mix}"
    output.mkdir(parents=True, exist_ok=True)
    table.write_csv(output / f"{model}.csv")
    with pl.Config(tbl_rows=30, fmt_str_lengths=60):
        print(table)
