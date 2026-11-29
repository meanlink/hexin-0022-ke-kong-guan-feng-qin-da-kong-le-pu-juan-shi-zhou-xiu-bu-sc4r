from bisect import bisect_right

from core.errors import DomainError
from domain import refit

CUT_CLEARANCE_MM = 0.25

PUNCH = "punch"
MASKED = "masked"
DEFERRED = "deferred"

NO_QUALIFIED_REFIT = "no_qualified_refit"
TEAR_RISK = "tear_risk"
EDGE_RISK = "edge_risk"
CLEARANCE = "clearance"


def interpolate(beat, time, positions):
    if beat < time[0] or beat > time[-1]:
        raise DomainError(422, "Cue falls outside the calibrated anchor interval")
    if beat == time[-1]:
        return positions[-1]
    right = bisect_right(time, beat)
    before, after = time[right - 1], time[right]
    offset = (beat - before) / (after - before)
    return positions[right - 1] + offset * (positions[right] - positions[right - 1])


def _axes(fit):
    return [beat for beat, _ in fit], [position for _, position in fit]


def _tear_at(masks, track, left, right):
    return next(
        (mask for mask in masks
         if mask["first_track"] <= track <= mask["last_track"]
         and left <= mask["to_mm"] and right >= mask["from_mm"]),
        None,
    )


def place(roll, knots, masks, cues):
    original, refits = refit.fit_variants(knots, roll["duration_ms"])
    axes = [_axes(fit) for fit in [original, *refits]]
    radius = roll["hole_mm"] / 2 + CUT_CLEARANCE_MM
    placed = []

    for cue in sorted(cues, key=lambda c: (c.beat_ms, c.track)):
        if cue.track > roll["tracks"]:
            raise DomainError(422, "Cue track does not exist on this roll")
        centers = [round(interpolate(cue.beat_ms, time, positions), 3) for time, positions in axes]
        center, low, high = centers[0], min(centers), max(centers)
        entry = {
            "beat_ms": cue.beat_ms,
            "track": cue.track,
            "center_mm": center,
            "mask_id": None,
            "status": PUNCH,
            "defer_reason": None,
            "low_mm": low,
            "high_mm": high,
            "centers": centers,
        }
        tear = _tear_at(masks, cue.track, center - radius, center + radius)
        if tear is not None:
            entry.update(mask_id=tear["id"], status=MASKED)
        elif not refits:
            entry.update(status=DEFERRED, defer_reason=NO_QUALIFIED_REFIT)
        else:
            left, right = low - radius, high + radius
            if _tear_at(masks, cue.track, left, right) is not None:
                entry.update(status=DEFERRED, defer_reason=TEAR_RISK)
            elif left < 0 or right > roll["stock_length_mm"]:
                entry.update(status=DEFERRED, defer_reason=EDGE_RISK)
        placed.append(entry)

    _defer_tight_pairs(placed, len(axes), roll["hole_mm"] + CUT_CLEARANCE_MM)
    for entry in placed:
        del entry["centers"]
    return placed


def _defer_tight_pairs(placed, fit_count, required_mm):
    """Defer both holes of any same-track pair whose clearance fails under any fit.

    Pairs are adjacent candidates in beat order; a hole already deferred stays
    deferred, so a tight pair next to it still defers its other hole.
    """
    by_track = {}
    for entry in placed:
        if entry["status"] == PUNCH:
            by_track.setdefault(entry["track"], []).append(entry)
    for entries in by_track.values():
        for first, second in zip(entries, entries[1:]):
            tight = any(
                second["centers"][index] - first["centers"][index] < required_mm
                for index in range(fit_count)
            )
            if tight:
                for entry in (first, second):
                    entry.update(status=DEFERRED, defer_reason=CLEARANCE)
