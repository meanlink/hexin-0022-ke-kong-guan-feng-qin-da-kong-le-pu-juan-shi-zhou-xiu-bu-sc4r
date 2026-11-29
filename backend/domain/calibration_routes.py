from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import calibration

router = APIRouter(tags=["Time-axis calibration"])


@router.post("/rolls/{roll_id}/calibrations", status_code=202)
def schedule_fit(roll_id: int, _user=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return calibration.schedule(conn, roll_id)


@router.get("/calibrations/{calibration_id}")
def get_fit(calibration_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return calibration.detail(conn, calibration_id)
