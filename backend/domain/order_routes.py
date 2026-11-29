from fastapi import APIRouter, Depends, Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from core.access import allow
from core.db import transaction
from domain import manifest, orders
from domain.punch_schema import OrderInput, SignoffInput

router = APIRouter(prefix="/punch-orders", tags=["Punch orders"])


@router.post("", status_code=201)
def draft(payload: OrderInput, user=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return orders.draft(conn, payload, user["id"])


@router.get("/{order_id}")
def read(order_id: int, _user=Depends(allow())):
    with transaction() as conn:
        return orders.detail(conn, order_id)


@router.post("/{order_id}/sign")
def sign(order_id: int, payload: SignoffInput, user=Depends(allow("admin"))):
    with transaction() as conn:
        body, status = orders.signoff(conn, order_id, user["id"], payload.acknowledged_masks)
    return JSONResponse(content=jsonable_encoder(body), status_code=status)


@router.get("/{order_id}/manifest.csv")
def export(order_id: int, _user=Depends(allow())):
    with transaction() as conn:
        content = manifest.export(conn, order_id)
    return Response(
        content=content,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="punch-order-{order_id}.csv"'},
    )
