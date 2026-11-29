from bisect import bisect_right

from core.errors import DomainError

CUT_CLEARANCE_MM = 0.25


def interpolate(beat, time, positions):
    if beat < time[0] or beat > time[-1]:
        raise DomainError(422, "Cue falls outside the calibrated anchor interval")
    if beat == time[-1]:
        return positions[-1]
    right = bisect_right(time, beat)
    before, after = time[right - 1], time[right]
    offset = (beat - before) / (after - before)
    return positions[right - 1] + offset * (positions[right] - positions[right - 1])


def place(roll, knots, masks, cues):
    rhythm = [k["beat_ms"] for k in knots]
    distance = [k["fitted_mm"] for k in knots]
    previous_by_track = {}
    result = []
    radius = roll["hole_mm"] / 2 + CUT_CLEARANCE_MM

    for cue in sorted(cues, key=lambda c: (c.beat_ms, c.track)):
        if cue.track > roll["tracks"]:
            raise DomainError(422, "Cue track does not exist on this roll")
        center = round(interpolate(cue.beat_ms, rhythm, distance), 3)
        left, right = center - radius, center + radius
        if left < 0 or right > roll["stock_length_mm"]:
            raise DomainError(422, "Cue hole would extend past the paper edge")

        tear = next(
            (mask for mask in masks
             if mask["first_track"] <= cue.track <= mask["last_track"]
             and left <= mask["to_mm"] and right >= mask["from_mm"]),
            None,
        )
        if tear is None:
            previous = previous_by_track.get(cue.track)
            if previous is not None and center - previous < roll["hole_mm"] + CUT_CLEARANCE_MM:
                raise DomainError(422, "Adjacent unmasked holes on the same track overlap or lack clearance")
            previous_by_track[cue.track] = center
        result.append((cue.beat_ms, cue.track, center, tear["id"] if tear else None))
    return result
