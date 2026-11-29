from core.errors import DomainError

from domain import order_store, punch_layout, roll_archive, tear_masks, warp_store


def detail(conn, order_id):
    row = order_store.get(conn, order_id)
    positions = order_store.positions(conn, order_id)
    masked = sum(position["mask_id"] is not None for position in positions)
    return {**row, "masked_count": masked, "punch_count": len(positions) - masked, "positions": positions}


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
    draft_order = order_store.get(conn, order_id)
    roll = roll_archive.get(conn, draft_order["roll_id"], lock=True)
    order = detail(conn, order_id)
    if order["state"] == "signed":
        return order
    roll_archive.require_open(roll)
    if order["revision"] != roll["survey_revision"]:
        raise DomainError(409, "The survey changed after drafting this punch order")
    if order["punch_count"] == 0:
        raise DomainError(409, "All cues are masked by paper damage")
    if order["masked_count"] != acknowledged_masks:
        raise DomainError(409, "Signoff must acknowledge the exact number of masked cues")

    order_store.sign(conn, order_id, admin_id)
    conn.execute("UPDATE rolls SET state='released' WHERE id=%s", (roll["id"],))
    return detail(conn, order_id)
