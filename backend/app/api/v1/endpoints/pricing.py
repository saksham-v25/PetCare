from fastapi import APIRouter
from app import legacy

router = APIRouter(tags=["pricing"])

router.add_api_route("/pricing/catalog", legacy.get_pricing_catalog, methods=["GET"])
