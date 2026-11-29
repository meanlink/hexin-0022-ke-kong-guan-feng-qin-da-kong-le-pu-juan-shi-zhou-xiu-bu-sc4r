from core.errors import DomainError

from domain import order_store, punch_layout, roll_archive, tear_masks, warp_store
from domain.punch_schema import Cue

PLAN_KEYS = ("beat_ms", "track", "center_mm", "mask_id", "status", "defer_reason", "low_mm", "high_mm")


def detail(conn, order_id):
    row = order_store.get(conn, order_id)
    positions = order_store.positions(conn, order_id)
    masked = sum(position["status"] == punch_layout.MASKED for position in positions)
    deferred = sum(position["status"] == punch_layout.DEFERRED for position in positions)
    return {
        **row,
        "masked_count": masked,
        "deferred_count": deferred,
        "punch_count": len(positions) - masked - deferred,
        "positions": positions,
    }


def draft(conn, request, operator_id):
    warp = warp_store.get(conn, request.calibration_id)
    roll = roll_archive.lock_open(conn, warp["roll_id"])
    if warp["state"] != "usable" or warp["revision"] != roll["survey_revision"]:
        raise DomainError(409, "A usable calibration for the current survey is required")
    layout = punch_layout.place(
        roll,
        warp_store.knots(conn, warp["id"]),
        tear_masks.for_roll(conn, roll["id"]),
        request.cues,
    )
    return detail(conn, order_store.insert(conn, request, operator_id, layout))


def signoff(conn, order_id, admin_id, acknowledged_masks):
    """Sign a draft and hand it over, returning (response body, HTTP status).

    A survey correction committed before the sign request forces a re-plan
    under the current survey revision; when the range, planned coordinates or
    deferral reasons change, the new plan is persisted and the supervisor must
    confirm it with a fresh sign request. Retrying an already signed order
    returns the signed order without repeating the handover.
    """
    draft_order = order_store.get(conn, order_id)
    roll = roll_archive.get(conn, draft_order["roll_id"], lock=True)
    order = detail(conn, order_id)
    if order["state"] == "signed":
        return order, 200
    roll_archive.require_open(roll)
    if order["revision"] != roll["survey_revision"]:
        order, changed = _replan_under_current_survey(conn, order, roll)
        if changed:
            return {
                "detail": "The corrected survey changed this draft; review the new plan and sign again",
                "order": order,
            }, 409
    if order["punch_count"] == 0:
        raise DomainError(409, "No cue in this order is cleared for punching")
    if order["masked_count"] != acknowledged_masks:
        raise DomainError(409, "Signoff must acknowledge the exact number of masked cues")
    order_store.sign(conn, order_id, admin_id)
    conn.execute("UPDATE rolls SET state='released' WHERE id=%s", (roll["id"],))
    return detail(conn, order_id), 200


def _replan_under_current_survey(conn, order, roll):
    """Recompute the draft against the roll's current survey revision.

    Returns (order detail, changed). A changed plan replaces the stored draft
    so the supervisor reviews exactly what a retry would punch; an unchanged
    plan only re-points the order at the current calibration.
    """
    calibration = warp_store.by_revision(conn, roll["id"], roll["survey_revision"])
    if calibration is None or calibration["state"] != "usable":
        raise DomainError(409, "A usable calibration for the current survey is required")
    cues = [Cue(beat_ms=position["beat_ms"], track=position["track"]) for position in order["positions"]]
    layout = punch_layout.place(
        roll,
        warp_store.knots(conn, calibration["id"]),
        tear_masks.for_roll(conn, roll["id"]),
        cues,
    )
    if _same_plan(order["positions"], layout):
        order_store.retarget(conn, order["id"], calibration["id"])
        return detail(conn, order["id"]), False
    order_store.replan(conn, order["id"], calibration["id"], layout)
    return detail(conn, order["id"]), True


def _same_plan(positions, layout):
    if len(positions) != len(layout):
        return False
    return all(
        all(position[key] == entry[key] for key in PLAN_KEYS)
        for position, entry in zip(positions, layout)
    )
