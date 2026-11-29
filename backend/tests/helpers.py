"""Fixtures shared by the punch-layout tests: real fits computed from anchor sets."""

from types import SimpleNamespace

from domain import isotonic_warp

DURATION_MS = 6000

# Mirrors the demo roll OR-1912-17: 520 mm of stock, 12 tracks, 2 mm holes.
ROLL = {
    "stock_length_mm": 520.0,
    "tracks": 12,
    "duration_ms": DURATION_MS,
    "hole_mm": 2.0,
}

DEMO_ANCHORS = [
    {"beat_ms": 500, "scan_mm": 41.0, "source": "pin"},
    {"beat_ms": 1500, "scan_mm": 117.0, "source": "scan"},
    {"beat_ms": 2150, "scan_mm": 169.0, "source": "scan"},
    {"beat_ms": 2500, "scan_mm": 165.0, "source": "scan"},
    {"beat_ms": 3000, "scan_mm": 246.0, "source": "scan"},
    {"beat_ms": 4100, "scan_mm": 334.0, "source": "scan"},
    {"beat_ms": 5500, "scan_mm": 455.0, "source": "pin"},
]

# Collinear survey: every qualified re-fit reproduces the original line.
LINEAR_ANCHORS = [
    {"beat_ms": 1000, "scan_mm": 100.0, "source": "pin"},
    {"beat_ms": 2000, "scan_mm": 200.0, "source": "scan"},
    {"beat_ms": 2500, "scan_mm": 250.0, "source": "scan"},
    {"beat_ms": 3000, "scan_mm": 300.0, "source": "scan"},
    {"beat_ms": 4000, "scan_mm": 400.0, "source": "scan"},
    {"beat_ms": 5000, "scan_mm": 500.0, "source": "pin"},
]

# One scan point (3000 -> 330) sits 30 mm above the otherwise collinear line.
SHIFTED_ANCHORS = [
    {"beat_ms": 1000, "scan_mm": 100.0, "source": "pin"},
    {"beat_ms": 2000, "scan_mm": 200.0, "source": "scan"},
    {"beat_ms": 2500, "scan_mm": 250.0, "source": "scan"},
    {"beat_ms": 3000, "scan_mm": 330.0, "source": "scan"},
    {"beat_ms": 4000, "scan_mm": 400.0, "source": "scan"},
    {"beat_ms": 5000, "scan_mm": 500.0, "source": "pin"},
]

# Dropping the 3000 ms anchor flattens the 2000-4000 ms segment to a slope that
# leaves same-track holes 30 ms apart without clearance; every other fit is fine.
CLEARANCE_ANCHORS = [
    {"beat_ms": 1000, "scan_mm": 100.0, "source": "pin"},
    {"beat_ms": 2000, "scan_mm": 200.0, "source": "scan"},
    {"beat_ms": 3000, "scan_mm": 290.0, "source": "scan"},
    {"beat_ms": 4000, "scan_mm": 295.0, "source": "scan"},
    {"beat_ms": 4500, "scan_mm": 400.0, "source": "scan"},
    {"beat_ms": 5000, "scan_mm": 500.0, "source": "pin"},
]

# Exactly five anchors: every leave-one-out re-fit falls below the minimum.
FIVE_ANCHORS = [
    {"beat_ms": 1000, "scan_mm": 100.0, "source": "pin"},
    {"beat_ms": 2000, "scan_mm": 200.0, "source": "scan"},
    {"beat_ms": 3000, "scan_mm": 300.0, "source": "scan"},
    {"beat_ms": 4000, "scan_mm": 400.0, "source": "scan"},
    {"beat_ms": 5000, "scan_mm": 500.0, "source": "pin"},
]

ALL_PIN_ANCHORS = [
    {"beat_ms": 1000, "scan_mm": 100.0, "source": "pin"},
    {"beat_ms": 2000, "scan_mm": 200.0, "source": "pin"},
    {"beat_ms": 3000, "scan_mm": 300.0, "source": "pin"},
    {"beat_ms": 4000, "scan_mm": 400.0, "source": "pin"},
    {"beat_ms": 5000, "scan_mm": 500.0, "source": "pin"},
]

# Survey whose holes end flush against the paper edge.
EDGE_ANCHORS = [
    {"beat_ms": 1000, "scan_mm": 490.0, "source": "pin"},
    {"beat_ms": 2000, "scan_mm": 495.0, "source": "scan"},
    {"beat_ms": 3000, "scan_mm": 500.0, "source": "scan"},
    {"beat_ms": 4000, "scan_mm": 505.0, "source": "scan"},
    {"beat_ms": 5000, "scan_mm": 510.0, "source": "scan"},
    {"beat_ms": 5500, "scan_mm": 516.0, "source": "pin"},
]


def knots_for(anchors, duration_ms=DURATION_MS):
    """Fit the anchors and return knot rows as warp_store.knots would."""
    warp = isotonic_warp.fit(anchors, duration_ms)
    assert warp.issue is None, warp.issue
    return [
        {
            "beat_ms": knot["beat_ms"],
            "scan_mm": knot["scan_mm"],
            "fitted_mm": knot["fitted_mm"],
            "weight": knot["weight"],
        }
        for knot in warp.knots
    ]


def cue(beat_ms, track):
    return SimpleNamespace(beat_ms=beat_ms, track=track)


def tear(mask_id, from_mm, to_mm, first_track, last_track, note="tear"):
    return {
        "id": mask_id,
        "from_mm": from_mm,
        "to_mm": to_mm,
        "first_track": first_track,
        "last_track": last_track,
        "note": note,
    }
