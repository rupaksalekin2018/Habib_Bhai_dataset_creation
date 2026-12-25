"""Select the theft meters and their classes for all the theft rates.

Each variant has a theft rate (1% to 30% of the meters) and a class mix.
We put the theft meters in one fixed sequence. A variant uses the first meters
of this sequence. Thus, a meter with theft at 1% also has theft at 2%, and so on.
"""

import numpy as np

from settings import CLASS_WEIGHTS, RATES, SPLITS

CLASSES = np.arange(1, 13)


def theft_meter_count(meters, percent):
    """Return the number of theft meters, rounded to the nearest meter."""
    return int(percent / 100 * meters + 0.5)


def next_class(shares, number, found, extra=0):
    """Return the class that needs a meter most.

    First, each class gets one meter. Then the next meter goes to the class with
    the largest difference between its target and the number of its meters.
    """
    if (found == 0).any():
        return int(np.argmax(found == 0))
    return int(np.argmax(shares * number - found + extra))


def order_theft_meters(classes, splits, flat, rng):
    """Return the sequence of the theft meters and their classes in each mix.

    classes and splits come from the reference variant (10%, uniform). Its theft
    meters come first and keep their class. Normal meters come after them.
    Some classes have no effect in a home with flat use. Thus, we do not add such
    homes. If the reference has such a home, its class is the same in both mixes.
    """
    split_names = list(SPLITS)
    split_shares = np.array(list(SPLITS.values()))
    count = theft_meter_count(len(classes), max(RATES))
    reference_count = int((classes > 0).sum())

    # Make one list of meters for each class and split, in a random sequence.
    pools = {}
    for theft_class in range(13):
        for s, name in enumerate(split_names):
            members = (classes == theft_class) & (splits == name)
            if theft_class == 0:
                members &= ~flat
            pools[theft_class, s] = list(rng.permutation(np.nonzero(members)[0]))

    weights = {mix: np.array(w) / sum(w) for mix, w in CLASS_WEIGHTS.items()}
    # Number of theft meters in each class (row) and split (column).
    found = {mix: np.zeros((12, len(SPLITS)), dtype=int) for mix in CLASS_WEIGHTS}
    order, chosen = [], {mix: [] for mix in CLASS_WEIGHTS}
    for number in range(1, count + 1):
        # The uniform mix sets the split and the meter.
        uniform = found["uniform"]
        c = next_class(weights["uniform"], number, uniform.sum(axis=1))
        source = c + 1 if number <= reference_count else 0
        need = (split_shares * number - uniform.sum(axis=0)
                + split_shares * (uniform[c].sum() + 1) - uniform[c])
        empty = [not pools[source, s] for s in range(len(SPLITS))]
        s = int(np.argmax(np.where(empty, -np.inf, need)))
        order.append(pools[source, s].pop())
        uniform[c, s] += 1
        chosen["uniform"].append(c + 1)

        # The nonuniform mix has the same meter, but it can have another class.
        other = found["nonuniform"]
        shares = weights["nonuniform"]
        extra = shares * (other[:, s].sum() + 1) - other[:, s]
        if not flat[order[-1]]:
            c = next_class(shares, number, other.sum(axis=1), extra)
        other[c, s] += 1
        chosen["nonuniform"].append(c + 1)
    return np.array(order), {mix: np.array(c) for mix, c in chosen.items()}
