from fastapi import APIRouter, Depends
from app.api.v1 import payments
from app.api.v1 import health
from app.api.deps import require_api_key

router = APIRouter()
router.include_router(payments.router, dependencies=[Depends(require_api_key)])
router.include_router(health.router)
