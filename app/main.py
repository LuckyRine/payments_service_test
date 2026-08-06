from fastapi import Depends, FastAPI

from app.api.router import router
from app.core.config import settings

app = FastAPI(title="Payments Service", version="0.99")

app.include_router(router, prefix=settings.api_v1_prefix)


