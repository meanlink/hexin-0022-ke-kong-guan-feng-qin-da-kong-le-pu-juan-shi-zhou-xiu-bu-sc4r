import pytest

from core.errors import DomainError
from domain import punch_layout

from helpers import (
    ALL_PIN_ANCHORS,
    CLEARANCE_ANCHORS,
    DEMO_ANCHORS,
    EDGE_ANCHORS,
    FIVE_ANCHORS,
    LINEAR_ANCHORS,
    ROLL,
    SHIFTED_ANCHORS,
    cue,
    knots_for,
    tear,
)


def test_punch_when_all_fits_agree_and_clear():
    layout = punch_layout.place(ROLL, knots_for(LINEAR_ANCHORS), [], [cue(2600, 1)])
    [entry] = layout
    assert entry["status"] == punch_layout.PUNCH
    assert entry["defer_reason"] is None
    assert entry["mask_id"] is None
    assert entry["center_mm"] == 260.0
    assert entry["low_mm"] == entry["center_mm"] == entry["high_mm"]


def test_envelope_spans_qualified_refits():
    # The shifted 3000 ms scan point pulls the original fit up to 365 mm while
    # re-fits without it or without its neighbours place the hole lower/higher.
    layout = punch_layout.place(ROLL, knots_for(SHIFTED_ANCHORS), [], [cue(3500, 1)])
    [entry] = layout
    assert entry["status"] == punch_layout.PUNCH
    assert entry["center_mm"] == 365.0
    assert entry["low_mm"] == 350.0   # re-fit without the shifted anchor
    assert entry["high_mm"] == 372.5  # re-fit without the 4000 ms anchor


def test_masked_when_original_fit_extent_touches_tear():
    masks = [tear(7, 364.0, 366.0, 1, 1)]
    layout = punch_layout.place(ROLL, knots_for(SHIFTED_ANCHORS), masks, [cue(3500, 1)])
    [entry] = layout
    assert entry["status"] == punch_layout.MASKED
    assert entry["mask_id"] == 7
    assert entry["defer_reason"] is None


def test_deferred_when_only_the_range_reaches_a_tear():
    # Original fit sits at 365 mm clear of the 368-375 mm tear, but the range
    # reaches 372.5 mm, so the hole may not be punched yet.
    masks = [tear(9, 368.0, 375.0, 1, 1)]
    layout = punch_layout.place(ROLL, knots_for(SHIFTED_ANCHORS), masks, [cue(3500, 1)])
    [entry] = layout
    assert entry["status"] == punch_layout.DEFERRED
    assert entry["defer_reason"] == punch_layout.TEAR_RISK
    assert entry["mask_id"] is None


def test_tear_on_other_tracks_does_not_defer():
    masks = [tear(9, 360.0, 380.0, 2, 5)]
    layout = punch_layout.place(ROLL, knots_for(SHIFTED_ANCHORS), masks, [cue(3500, 1)])
    [entry] = layout
    assert entry["status"] == punch_layout.PUNCH


def test_deferred_when_range_crosses_paper_edge():
    roll = {**ROLL, "stock_length_mm": 517.0}
    layout = punch_layout.place(roll, knots_for(EDGE_ANCHORS), [], [cue(5500, 1)])
    [entry] = layout
    assert entry["status"] == punch_layout.DEFERRED
    assert entry["defer_reason"] == punch_layout.EDGE_RISK


def test_deferred_when_no_qualified_refit():
    for anchors in (FIVE_ANCHORS, ALL_PIN_ANCHORS):
        layout = punch_layout.place(ROLL, knots_for(anchors), [], [cue(2600, 1)])
        [entry] = layout
        assert entry["status"] == punch_layout.DEFERRED
        assert entry["defer_reason"] == punch_layout.NO_QUALIFIED_REFIT


def test_masked_stays_masked_without_qualified_refit():
    masks = [tear(3, 259.0, 261.0, 1, 1)]
    layout = punch_layout.place(ROLL, knots_for(FIVE_ANCHORS), masks, [cue(2600, 1)])
    [entry] = layout
    assert entry["status"] == punch_layout.MASKED
    assert entry["mask_id"] == 3


def test_clearance_pair_deferred_when_any_single_fit_is_tight():
    # Original fit leaves 2.7 mm between the holes, but the re-fit without the
    # 3000 ms anchor flattens the segment and leaves only ~1.4 mm.
    layout = punch_layout.place(
        ROLL, knots_for(CLEARANCE_ANCHORS), [], [cue(2100, 2), cue(2130, 2), cue(4600, 2)],
    )
    first, second, third = layout
    assert first["status"] == punch_layout.DEFERRED
    assert first["defer_reason"] == punch_layout.CLEARANCE
    assert second["status"] == punch_layout.DEFERRED
    assert second["defer_reason"] == punch_layout.CLEARANCE
    assert third["status"] == punch_layout.PUNCH


def test_clearance_uses_per_fit_positions_not_the_range():
    # The hole ranges overlap heavily, yet every single fit keeps at least the
    # required clearance between the pair, so both holes may be punched.
    layout = punch_layout.place(ROLL, knots_for(SHIFTED_ANCHORS), [], [cue(3400, 1), cue(3500, 1)])
    assert [entry["status"] for entry in layout] == [punch_layout.PUNCH, punch_layout.PUNCH]


def test_masked_hole_does_not_join_clearance_pairs():
    # The 2610 ms cue is masked; the remaining pair sits 8 mm apart. If the
    # masked hole joined the clearance pairs, the 2630 ms cue would be 2 mm
    # from it and both would be deferred.
    masks = [tear(4, 260.8, 261.2, 2, 2)]
    layout = punch_layout.place(
        ROLL, knots_for(LINEAR_ANCHORS), masks, [cue(2550, 2), cue(2610, 2), cue(2630, 2)],
    )
    first, masked, last = layout
    assert masked["status"] == punch_layout.MASKED
    assert first["status"] == punch_layout.PUNCH
    assert last["status"] == punch_layout.PUNCH


def test_demo_roll_story_still_punches_two_and_masks_one():
    masks = [tear(1, 238.0, 255.0, 3, 5, "引带裂缝从三号轨延伸到五号轨")]
    layout = punch_layout.place(
        ROLL, knots_for(DEMO_ANCHORS), masks, [cue(2600, 1), cue(3000, 4), cue(3000, 9)],
    )
    by_track = {entry["track"]: entry for entry in layout}
    assert by_track[1]["status"] == punch_layout.PUNCH
    assert by_track[4]["status"] == punch_layout.MASKED
    assert by_track[4]["mask_id"] == 1
    assert by_track[9]["status"] == punch_layout.PUNCH


def test_cue_outside_anchor_interval_rejected():
    with pytest.raises(DomainError) as excinfo:
        punch_layout.place(ROLL, knots_for(LINEAR_ANCHORS), [], [cue(6000, 1)])
    assert excinfo.value.status == 422


def test_cue_on_unknown_track_rejected():
    with pytest.raises(DomainError) as excinfo:
        punch_layout.place(ROLL, knots_for(LINEAR_ANCHORS), [], [cue(2600, 13)])
    assert excinfo.value.status == 422
