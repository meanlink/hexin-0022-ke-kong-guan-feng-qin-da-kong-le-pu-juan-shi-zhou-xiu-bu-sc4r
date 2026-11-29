from dataclasses import dataclass

import numpy as np
from sklearn.isotonic import IsotonicRegression


@dataclass(frozen=True)
class Warp:
    knots: list[dict]
    weighted_rmse_mm: float | None
    largest_gap_ms: int | None
    issue: str | None


def fit(anchors, duration_ms):
    if len(anchors) < 5:
        return Warp([], None, None, "At least five timing anchors are required")
    if anchors[0]["source"] != "pin" or anchors[-1]["source"] != "pin":
        return Warp([], None, None, "Both ends of the fitted interval need physical pin anchors")

    time = np.array([row["beat_ms"] for row in anchors])
    scanned = np.array([row["scan_mm"] for row in anchors])
    weights = np.array([3 if row["source"] == "pin" else 1 for row in anchors])
    fitted = IsotonicRegression(increasing=True).fit_transform(time, scanned, sample_weight=weights)
    rmse = float(np.sqrt(np.average((fitted - scanned) ** 2, weights=weights)))
    gap = int(np.diff(time).max())
    issue = None
    if fitted[-1] - fitted[0] < 20:
        issue = "The fitted interval covers less than 20 mm of travel"
    elif gap * 3 > duration_ms:
        issue = "Timing anchors leave a gap longer than one third of the score"
    elif rmse > 6:
        issue = "Weighted anchor error exceeds 6 mm"
    knots = [
        {"beat_ms": int(t), "scan_mm": float(scan), "fitted_mm": float(value), "weight": int(weight)}
        for t, scan, value, weight in zip(time, scanned, fitted, weights, strict=True)
    ]
    return Warp(knots, rmse, gap, issue)
