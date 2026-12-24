"""Train a small convolutional network to find the meters with theft.

The network sees one year of a meter as an image: days x 24 hours.
Example:  python train_dl.py fluvius
"""

import argparse
import copy

import numpy as np
import torch
from sklearn.metrics import average_precision_score
from torch import nn

from load_data import load_split
from results import save_results
from settings import FOLDERS, SEED, dataset_folder


class TheftNet(nn.Module):
    def __init__(self):
        super().__init__()

        def block(inputs, outputs, pool):
            return nn.Sequential(
                nn.Conv2d(inputs, outputs, (7, 5), padding=(3, 2)),
                nn.BatchNorm2d(outputs), nn.ReLU(), nn.MaxPool2d(pool))

        self.layers = nn.Sequential(
            block(1, 16, (3, 1)), block(16, 32, (3, 2)), block(32, 64, (3, 2)))
        self.output = nn.Sequential(nn.Dropout(0.3), nn.Linear(128, 1))

    def forward(self, x):
        x = self.layers(x.unsqueeze(1))
        x = torch.cat([x.amax(dim=(2, 3)), x.mean(dim=(2, 3))], dim=1)
        return self.output(x).squeeze(1)


def scale(kwh):
    """Divide by the mean of the meter, then reduce the effect of high peaks."""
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
    parser.add_argument("--meters", type=int, help="largest number of training meters")
    parser.add_argument("--epochs", type=int, default=30)
    options = parser.parse_args()
    folder = dataset_folder(options.name)
    torch.manual_seed(SEED)
    device = "cuda" if torch.cuda.is_available() else (
        "mps" if torch.backends.mps.is_available() else "cpu")

    x, classes = {}, {}
    for split in ("train", "validation", "test"):
        kwh, classes[split] = load_split(folder, split, options.meters)
        x[split] = scale(kwh)
    target = torch.from_numpy((classes["train"] > 0).astype(np.float32))

    model = TheftNet().to(device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.002, weight_decay=0.01)
    weight = (target == 0).sum() / target.sum()
    loss_function = nn.BCEWithLogitsLoss(pos_weight=weight.to(device))

    best_score, best_model = -1, None
    for epoch in range(options.epochs):
        model.train()
        for rows in torch.randperm(len(target)).split(64):
            optimizer.zero_grad()
            loss = loss_function(model(x["train"][rows].to(device)),
                                 target[rows].to(device))
            loss.backward()
            optimizer.step()
        score = average_precision_score(classes["validation"] > 0,
                                        predict(model, x["validation"], device))
        print(f"epoch {epoch + 1}: validation average precision {score:.3f}", flush=True)
        if score > best_score:
            best_score, best_model = score, copy.deepcopy(model.state_dict())

    model.load_state_dict(best_model)
    save_results(folder, "convolutional_network", len(target),
                 classes["validation"], predict(model, x["validation"], device),
                 classes["test"], predict(model, x["test"], device))


if __name__ == "__main__":
    main()
