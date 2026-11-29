from domain import refit

from helpers import (
    ALL_PIN_ANCHORS,
    DEMO_ANCHORS,
    DURATION_MS,
    FIVE_ANCHORS,
    LINEAR_ANCHORS,
    knots_for,
)


def test_refit_drops_only_ordinary_anchors():
    original, refits = refit.fit_variants(knots_for(LINEAR_ANCHORS), DURATION_MS)
    assert [beat for beat, _ in original] == [1000, 2000, 2500, 3000, 4000, 5000]
    dropped = []
    for fit in refits:
        beats = [beat for beat, _ in fit]
        missing = {beat for beat, _ in original} - set(beats)
        assert len(missing) == 1
        dropped.append(missing.pop())
    assert sorted(dropped) == [2000, 2500, 3000, 4000]  # pin anchors are never dropped


def test_refit_excludes_unqualified_variants():
    # Dropping the 4100 ms anchor leaves a 2500 ms gap, longer than a third of
    # the 6000 ms score, so that re-fit is not qualified and cannot be used.
    _, refits = refit.fit_variants(knots_for(DEMO_ANCHORS), DURATION_MS)
    assert len(refits) == 4
    for fit in refits:
        assert 4100 in [beat for beat, _ in fit]


def test_refit_without_ordinary_anchors_has_no_variants():
    _, refits = refit.fit_variants(knots_for(ALL_PIN_ANCHORS), DURATION_MS)
    assert refits == []


def test_refit_below_minimum_anchors_has_no_variants():
    _, refits = refit.fit_variants(knots_for(FIVE_ANCHORS), DURATION_MS)
    assert refits == []
