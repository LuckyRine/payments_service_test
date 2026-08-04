from fastapi import Depends, FastAPI

from app.core.security import require_api_key

app = FastAPI(title="Payments Service", version="0.1.0")


@app.get("/health")
async def health() -> dict[str, str]:
    """Unauthenticated liveness probe (used by the compose healthcheck)."""
    return {"status": "ok"}



@app.get("/api/v1/ping", dependencies=[Depends(require_api_key)])
async def ping() -> dict[str, str]:
    """Placeholder authed endpoint to prove X-API-Key works end to end."""
    return {"pong": "ok"}