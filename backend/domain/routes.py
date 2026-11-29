from fastapi import APIRouter

from domain import calibration_routes, order_routes, survey_routes

router = APIRouter()
for module in (survey_routes, calibration_routes, order_routes):
    router.include_router(module.router)
