from fastapi import Depends, FastAPI

from app.api.deps import require_api_key
from app.api.router import router
app = FastAPI(title="Payments Service", version="0.99")

app.include_router(router, dependencies=[Depends(require_api_key)])


