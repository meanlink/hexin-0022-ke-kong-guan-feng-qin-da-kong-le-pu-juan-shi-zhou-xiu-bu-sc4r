from core.jobs import enqueue

from domain import anchors, isotonic_warp, roll_archive, warp_store

TASK = "roll_fit"


def schedule(conn, roll_id):
    roll = roll_archive.lock_open(conn, roll_id)
    revision = roll["survey_revision"]
    previous = warp_store.by_revision(conn, roll_id, revision)
    if previous is not None:
        return previous
    job = enqueue(conn, TASK, {"roll_id": roll_id, "revision": revision})
    return warp_store.create(conn, roll_id, revision, job["id"])


def execute(conn, roll_id, revision):
    roll = roll_archive.get(conn, roll_id, lock=True)
    entry = warp_store.by_revision(conn, roll_id, revision)
    calibration_id = entry["id"]
    if roll["state"] != "open" or roll["survey_revision"] != revision:
        conn.execute(
            "UPDATE roll_calibrations SET state='stale', issue='The survey changed before fitting' WHERE id=%s",
            (calibration_id,),
        )
        return {"calibration_id": calibration_id, "state": "stale"}
    observed = anchors.readings(conn, roll_id)
    warp = isotonic_warp.fit(observed, roll["duration_ms"])
    warp_store.save(conn, calibration_id, len(observed), warp)
    return {
        "calibration_id": calibration_id,
        "state": "usable" if warp.issue is None else "needs_survey",
        "anchor_count": len(observed),
        "weighted_rmse_mm": warp.weighted_rmse_mm,
        "issue": warp.issue,
    }


def detail(conn, calibration_id):
    entry = warp_store.get(conn, calibration_id)
    return {**entry, "knots": warp_store.knots(conn, calibration_id)}
