from core.errors import DomainError

ROLL_FIELDS = "id, accession, score_name, stock_length_mm, tracks, duration_ms, hole_mm, survey_revision, state"


def list_rolls(conn):
    return conn.execute(f"SELECT {ROLL_FIELDS} FROM rolls ORDER BY id").fetchall()


def create(conn, roll):
    return conn.execute(
        "INSERT INTO rolls(accession, score_name, stock_length_mm, tracks, duration_ms, hole_mm) "
        f"VALUES (%s, %s, %s, %s, %s, %s) RETURNING {ROLL_FIELDS}",
        (roll.accession, roll.score_name, roll.stock_length_mm, roll.tracks, roll.duration_ms, roll.hole_mm),
    ).fetchone()


def get(conn, roll_id, *, lock=False):
    query = f"SELECT {ROLL_FIELDS} FROM rolls WHERE id=%s"
    if lock:
        query += " FOR UPDATE"
    row = conn.execute(query, (roll_id,)).fetchone()
    if row is None:
        raise DomainError(404, "Roll not found")
    return row


def lock_open(conn, roll_id):
    roll = get(conn, roll_id, lock=True)
    require_open(roll)
    return roll


def require_open(roll):
    if roll["state"] != "open":
        raise DomainError(409, "The paper roll has already been released")


def bump_revision(conn, roll_id):
    return conn.execute(
        "UPDATE rolls SET survey_revision=survey_revision+1 WHERE id=%s RETURNING survey_revision",
        (roll_id,),
    ).fetchone()["survey_revision"]
