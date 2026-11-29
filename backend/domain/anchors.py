from core.errors import DomainError

from domain import roll_archive


def readings(conn, roll_id):
    return conn.execute(
        "SELECT id, beat_ms, scan_mm, source FROM timing_anchors WHERE roll_id=%s ORDER BY beat_ms",
        (roll_id,),
    ).fetchall()


def record(conn, roll_id, anchor):
    roll = roll_archive.lock_open(conn, roll_id)
    if anchor.beat_ms > roll["duration_ms"] or anchor.scan_mm > roll["stock_length_mm"]:
        raise DomainError(422, "Anchor must be on the score and within the paper roll")
    if conn.execute("SELECT count(*) AS n FROM timing_anchors WHERE roll_id=%s", (roll_id,)).fetchone()["n"] >= 2048:
        raise DomainError(409, "This roll already has 2048 timing anchors")
    result = conn.execute(
        "INSERT INTO timing_anchors(roll_id, beat_ms, scan_mm, source) "
        "VALUES (%s, %s, %s, %s) RETURNING id, beat_ms, scan_mm, source",
        (roll_id, anchor.beat_ms, anchor.scan_mm, anchor.source),
    ).fetchone()
    return {**result, "revision": roll_archive.bump_revision(conn, roll_id)}


def withdraw(conn, roll_id, anchor_id):
    roll_archive.lock_open(conn, roll_id)
    result = conn.execute(
        "DELETE FROM timing_anchors WHERE roll_id=%s AND id=%s RETURNING id",
        (roll_id, anchor_id),
    ).fetchone()
    if result is None:
        raise DomainError(404, "Timing anchor not found on this roll")
    return {"withdrawn_anchor": anchor_id, "revision": roll_archive.bump_revision(conn, roll_id)}
