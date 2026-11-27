"""The first merge() written for this tutorial, kept verbatim to reproduce its bug.

run_steps.py `debug` swaps it into bpe.py to show the failure; do not use it.
"""


def merge(ids, pair, new_id):
    """Replace every occurrence of `pair` in `ids` with `new_id`."""
    positions = [i for i in range(len(ids) - 1) if (ids[i], ids[i + 1]) == pair]
    out = list(ids)
    for i in reversed(positions):  # right to left, so earlier indices stay valid
        out[i:i + 2] = [new_id]
    return out
