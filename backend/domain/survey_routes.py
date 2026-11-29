from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import anchors, roll_archive, tear_masks
from domain.survey_schema import AnchorInput, RollInput, TearInput

router = APIRouter(prefix="/rolls", tags=["Roll archive and survey"])
write_role = allow("operator", "admin")


@router.get("")
def list_rolls(_user=Depends(allow())):
    with transaction() as conn:
        return roll_archive.list_rolls(conn)


@router.post("", status_code=201)
def create_roll(payload: RollInput, _user=Depends(write_role)):
    with transaction() as conn:
        return roll_archive.create(conn, payload)


@router.get("/{roll_id}/survey")
def read_survey(roll_id: int, _user=Depends(allow())):
    with transaction() as conn:
        roll = roll_archive.get(conn, roll_id, lock=True)
        return {"roll": roll, "anchors": anchors.readings(conn, roll_id), "tears": tear_masks.for_roll(conn, roll_id)}


@router.post("/{roll_id}/anchors", status_code=201)
def write_anchor(roll_id: int, payload: AnchorInput, _user=Depends(write_role)):
    with transaction() as conn:
        return anchors.record(conn, roll_id, payload)


@router.delete("/{roll_id}/anchors/{anchor_id}")
def withdraw_anchor(roll_id: int, anchor_id: int, _user=Depends(write_role)):
    with transaction() as conn:
        return anchors.withdraw(conn, roll_id, anchor_id)


@router.post("/{roll_id}/tears", status_code=201)
def write_tear(roll_id: int, payload: TearInput, _user=Depends(write_role)):
    with transaction() as conn:
        return tear_masks.record(conn, roll_id, payload)
