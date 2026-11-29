from core.errors import DomainError


def insert(conn, request, operator_id, layout):
    order_id = conn.execute(
        "INSERT INTO punch_orders(calibration_id, reference, operator_id) VALUES (%s, %s, %s) RETURNING id",
        (request.calibration_id, request.reference, operator_id),
    ).fetchone()["id"]
    with conn.cursor() as rows:
        rows.executemany(
            "INSERT INTO punch_positions(order_id, beat_ms, track, center_mm, mask_id) VALUES (%s, %s, %s, %s, %s)",
            [(order_id, *position) for position in layout],
        )
    return order_id


def get(conn, order_id):
    row = conn.execute(
        "SELECT p.*, c.roll_id, c.revision FROM punch_orders p "
        "JOIN roll_calibrations c ON c.id=p.calibration_id WHERE p.id=%s",
        (order_id,),
    ).fetchone()
    if row is None:
        raise DomainError(404, "Punch order not found")
    return row


def positions(conn, order_id):
    return conn.execute(
        "SELECT p.beat_ms, p.track, p.center_mm, p.mask_id, m.note AS mask_note FROM punch_positions p "
        "LEFT JOIN tear_masks m ON m.id=p.mask_id WHERE p.order_id=%s ORDER BY p.beat_ms, p.track",
        (order_id,),
    ).fetchall()


def sign(conn, order_id, admin_id):
    conn.execute(
        "UPDATE punch_orders SET state='signed', signed_by=%s, signed_at=now() WHERE id=%s",
        (admin_id, order_id),
    )
