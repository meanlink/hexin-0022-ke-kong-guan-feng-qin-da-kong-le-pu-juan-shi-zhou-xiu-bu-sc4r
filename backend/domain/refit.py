"""Leave-one-out re-fits bounding how far one wrong ordinary anchor can move a hole."""

from domain import isotonic_warp


def _anchors(knots):
    return [
        {
            "beat_ms": knot["beat_ms"],
            "scan_mm": knot["scan_mm"],
            "source": "pin" if knot["weight"] == 3 else "scan",
        }
        for knot in knots
    ]


def fit_variants(knots, duration_ms):
    """Return the stored fit and every qualified leave-one-out re-fit.

    The first element of the pair is the original fit as stored, the second is
    the list of re-fits computed by dropping one ordinary (weight-1) anchor at a
    time and keeping only those that pass the same quality gates as the original
    calibration. Each fit is a list of (beat_ms, fitted_mm) pairs ordered by
    beat. An empty re-fit list means no qualified re-fit exists.
    """
    original = [(knot["beat_ms"], knot["fitted_mm"]) for knot in knots]
    anchors = _anchors(knots)
    refits = []
    for dropped, anchor in enumerate(anchors):
        if anchor["source"] != "scan":
            continue
        warp = isotonic_warp.fit(anchors[:dropped] + anchors[dropped + 1:], duration_ms)
        if warp.issue is None:
            refits.append([(knot["beat_ms"], knot["fitted_mm"]) for knot in warp.knots])
    return original, refits
