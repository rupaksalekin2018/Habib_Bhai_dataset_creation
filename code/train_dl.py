"""Train a small convolutional network to find the weeks with theft.

The network sees one year of a meter as an image: days x 24 hours.
It gives one score for each week of the year.
Example:  python train_dl.py fluvius
"""

import argparse
import copy

import numpy as np
import torch
from sklearn.metrics import average_precision_score
from torch import nn

from load_data import load_split
from make_full_files import add_variant_options
from results import save_results
from settings import EPOCHS, FOLDERS, SEED, TRAIN_METERS, variant_folder


class TheftNet(nn.Module):
    def __init__(self):
        super().__init__()

        def block(inputs, outputs, pool):
            return nn.Sequential(
                nn.Conv2d(inputs, outputs, (7, 5), padding=(3, 2)),
                nn.BatchNorm2d(outputs), nn.ReLU(), nn.MaxPool2d(pool))

        # The second layer changes 364 days to 52 weeks.
        self.layers = nn.Sequential(
            block(1, 16, (1, 2)), block(16, 32, (7, 2)), block(32, 64, (1, 2)))
        self.output = nn.Sequential(nn.Dropout(0.3), nn.Conv1d(128, 1, 1))

    def forward(self, x):
        x = self.layers(x.unsqueeze(1))
        x = torch.cat([x.amax(dim=3), x.mean(dim=3)], dim=1)
        return self.output(x).squeeze(1)


def scale(kwh):
    """Divide by the mean of the year, then reduce the effect of high peaks."""
    mean = kwh.mean(axis=(1, 2), keepdims=True)
    return torch.from_numpy(np.log1p(kwh / mean))


def predict(model, x, device):
    model.eval()
    with torch.no_grad():
        parts = [torch.sigmoid(model(part.to(device))).cpu() for part in x.split(256)]
    return torch.cat(parts).numpy()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("name", choices=FOLDERS)
    add_variant_options(parser)
    options = parser.parse_args()
    name = options.name
    folder = variant_folder(name, options.rate, options.mix)
    torch.manual_seed(SEED)
    device = "cuda" if torch.cuda.is_available() else (
        "mps" if torch.backends.mps.is_available() else "cpu")

    x, classes = {}, {}
    for split in ("train", "validation", "test"):
        kwh, classes[split] = load_split(folder, split, TRAIN_METERS[name])
        x[split] = scale(kwh)
    target = torch.from_numpy((classes["train"] > 0).astype(np.float32))

    model = TheftNet().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=0.01)
    loss_function = nn.BCEWithLogitsLoss()

    best_score, best_model = -1, None
    for epoch in range(EPOCHS[name]):
        model.train()
        for rows in torch.randperm(len(target)).split(64):
            optimizer.zero_grad()
            loss = loss_function(model(x["train"][rows].to(device)),
                                 target[rows].to(device))
            loss.backward()
            optimizer.step()
        found = predict(model, x["validation"], device)
        score = average_precision_score(classes["validation"].reshape(-1) > 0,
                                        found.reshape(-1))
        print(f"epoch {epoch + 1}: validation average precision {score:.3f}", flush=True)
        if score > best_score:
            best_score, best_model = score, copy.deepcopy(model.state_dict())

    model.load_state_dict(best_model)
    scores = {split: predict(model, x[split], device).reshape(-1)
              for split in ("validation", "test")}
    save_results(options, "convolutional_network", target.numel(),
                 classes["validation"].reshape(-1), scores["validation"],
                 classes["test"].reshape(-1), scores["test"])


if __name__ == "__main__":
    main()
