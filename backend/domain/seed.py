def seed(conn):
    row = conn.execute(
        "INSERT INTO rolls(accession, score_name, stock_length_mm, tracks, duration_ms, hole_mm, survey_revision) "
        "VALUES ('OR-1912-17', '雨廊行板录音对照片', 520, 12, 6000, 2, 7) "
        "ON CONFLICT (accession) DO NOTHING RETURNING id"
    ).fetchone()
    if row is None:
        return
    roll_id = row["id"]
    anchors = [
        (500, 41, "pin"),
        (1500, 117, "scan"),
        (2150, 169, "scan"),
        (2500, 165, "scan"),
        (3000, 246, "scan"),
        (4100, 334, "scan"),
    ]
    with conn.cursor() as batch:
        batch.executemany(
            "INSERT INTO timing_anchors(roll_id, beat_ms, scan_mm, source) VALUES (%s, %s, %s, %s)",
            [(roll_id, *anchor) for anchor in anchors],
        )
    conn.execute(
        "INSERT INTO tear_masks(roll_id, from_mm, to_mm, first_track, last_track, note) "
        "VALUES (%s, 238, 255, 3, 5, '引带裂缝从三号轨延伸到五号轨')",
        (roll_id,),
    )
