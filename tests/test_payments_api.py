import pytest

from app.core.config import settings

HEADERS = {"X-API-Key": settings.api_key}
BAD_HEADERS = {"X-API-Key": "bad key"}
BODY = {
    "amount": "150.00", "currency": "EUR", "description": "api",
    "metadata": {"k": "v"}, "web_hook_url": "https://example.com/",
}

@pytest.mark.asyncio
async def test_create_returns_202(client):
    r = await client.post(
        "/api/v1/payments",
        json=BODY,
        headers={**HEADERS, "Idempotency-Key": "api-1"},
    )
    assert r.status_code == 202
    data = r.json()
    assert data["status"] == "pending"
    assert "payment_id" in data and "created_at" in data

@pytest.mark.asyncio
async def test_duplicate_create_returns_200(client):
    r = await client.post(
        "/api/v1/payments",
        json=BODY,
        headers={**HEADERS, "Idempotency-Key": "api-1"},
    )
    assert r.status_code == 202
    r = await client.post(
        "/api/v1/payments",
        json=BODY,
        headers={**HEADERS, "Idempotency-Key": "api-1"},
    )
    assert r.status_code == 200

@pytest.mark.asyncio
async def test_missing_idempotency_key_422(client):
    r = await client.post("/api/v1/payments", json=BODY, headers=HEADERS)
    assert r.status_code == 422

@pytest.mark.asyncio
async def test_bad_api_key_create_401(client):
    r = await client.post(
        "/api/v1/payments",
        json=BODY,
        headers={**BAD_HEADERS, "Idempotency-Key": "api-1"},
    )
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_bad_api_key_get_401(client):
    import uuid
    r = await client.get(f"/api/v1/payments/{uuid.uuid4()}", headers=BAD_HEADERS)
    assert r.status_code == 401

@pytest.mark.asyncio
async def test_get_200(client):
    r = await client.post(
        "/api/v1/payments",
        json=BODY,
        headers={**HEADERS, "Idempotency-Key": "api-1"},
    )
    payment_id = r.json()["payment_id"]
    r = await client.get(f"/api/v1/payments/{payment_id}", headers=HEADERS)
    assert r.status_code == 200
    data = r.json()
    assert data["id"] == payment_id

@pytest.mark.asyncio
async def test_get_nonexistent_404(client):
    import uuid
    r = await client.get(f"/api/v1/payments/{uuid.uuid4()}", headers=HEADERS)
    assert r.status_code == 404