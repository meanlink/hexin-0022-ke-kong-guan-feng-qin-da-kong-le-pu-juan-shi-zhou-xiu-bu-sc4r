from core.errors import DomainError

from domain import calibration


def run(conn, kind, payload):
    if kind != calibration.TASK:
        raise DomainError(422, "Unknown roll workshop task")
    return calibration.execute(conn, payload["roll_id"], payload["revision"])
