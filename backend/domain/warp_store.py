from core.errors import DomainError


def create(conn, roll_id, revision, job_id):
    return conn.execute(
        "INSERT INTO roll_calibrations(roll_id, revision, job_id) VALUES (%s, %s, %s) RETURNING *",
        (roll_id, revision, job_id),
    ).fetchone()


def by_revision(conn, roll_id, revision):
    return conn.execute(
        "SELECT * FROM roll_calibrations WHERE roll_id=%s AND revision=%s",
        (roll_id, revision),
    ).fetchone()


def get(conn, calibration_id):
    entry = conn.execute("SELECT * FROM roll_calibrations WHERE id=%s", (calibration_id,)).fetchone()
    if entry is None:
        raise DomainError(404, "Calibration not found")
    return entry


def knots(conn, calibration_id):
    return conn.execute(
        "SELECT beat_ms, scan_mm, fitted_mm, weight FROM warp_knots WHERE calibration_id=%s ORDER BY beat_ms",
        (calibration_id,),
    ).fetchall()


def save(conn, calibration_id, anchor_count, warp):
    for point in warp.knots:
        conn.execute(
            "INSERT INTO warp_knots(calibration_id, beat_ms, scan_mm, fitted_mm, weight) VALUES (%s, %s, %s, %s, %s)",
            (calibration_id, point["beat_ms"], point["scan_mm"], point["fitted_mm"], point["weight"]),
        )
    state = "usable" if warp.issue is None else "needs_survey"
    conn.execute(
        "UPDATE roll_calibrations SET state=%s, anchor_count=%s, weighted_rmse_mm=%s, largest_gap_ms=%s, "
        "issue=%s WHERE id=%s",
        (state, anchor_count, warp.weighted_rmse_mm, warp.largest_gap_ms, warp.issue, calibration_id),
    )
