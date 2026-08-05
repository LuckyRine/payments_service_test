import uuid

from fastapi import APIRouter, Depends, HTTPException, Header, Response

from app.api.deps import get_payment_service, require_api_key
from app.models.payment import Payment

from app.schemas.payment import PaymentCreate, PaymentCreateResponse, PaymentDetails
from fastapi import status, Query

from app.services.payments import PaymentService

router = APIRouter(prefix="/payments", tags=["payments"])


@router.post("", response_model=PaymentCreateResponse, status_code=status.HTTP_202_ACCEPTED)
async def create_payment(
        payload: PaymentCreate,
        response: Response,
        service: PaymentService = Depends(get_payment_service),
        idempotency_key: str = Header(..., alias="Idempotency-Key"),
) -> PaymentCreateResponse:

    payment, created = await service.create_payment(payload, idempotency_key)

    if not created:
        # повторный запрос с тем же ключом — ресурс уже существует
        response.status_code = status.HTTP_200_OK

    return PaymentCreateResponse(
        payment_id=payment.id,
        status=payment.status,
        created_at=payment.created_at,
    )

@router.get("/{payment_id}", response_model=PaymentDetails, status_code=status.HTTP_200_OK)
async def get_payment(
        payment_id: uuid.UUID,
        service: PaymentService = Depends(get_payment_service)
) -> PaymentDetails:
    payment = await service.get_payment_by_id(payment_id)
    if not payment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Payment not found")
    return PaymentDetails.model_validate(payment)

