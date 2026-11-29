import csv
from io import StringIO

from core.errors import DomainError

from domain import orders, punch_layout, roll_archive


def export(conn, order_id):
    order = orders.detail(conn, order_id)
    if order["state"] != "signed":
        raise DomainError(409, "A signed punch order is required before export")
    roll = roll_archive.get(conn, order["roll_id"])
    output = StringIO()
    writer = csv.writer(output, lineterminator="\n")
    writer.writerow(["roll", "order", "beat_ms", "track", "center_mm", "hole_mm"])
    for row in order["positions"]:
        if row["status"] == punch_layout.PUNCH:
            writer.writerow([
                roll["accession"], order["reference"], row["beat_ms"], row["track"],
                f"{row['center_mm']:.3f}", f"{roll['hole_mm']:.3f}",
            ])
    return output.getvalue()
