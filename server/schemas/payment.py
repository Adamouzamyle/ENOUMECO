from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)

from models.payment import PaymentMode


def clean_text(value: Optional[str]) -> Optional[str]:
    """Nettoie une valeur texte facultative."""

    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    return value


class PaymentBase(BaseModel):
    """DonnÃ©es communes d'un paiement."""

    student_id: int = Field(
        ...,
        gt=0,
    )

    amount: Decimal = Field(
        ...,
        gt=0,
        max_digits=12,
        decimal_places=2,
    )

    payment_mode: PaymentMode = PaymentMode.ESPECES

    payment_date: date

    period: Optional[str] = Field(
        default=None,
        max_length=50,
    )

    notes: Optional[str] = None

    @field_validator("period", "notes")
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class PaymentCreate(PaymentBase):
    """DonnÃ©es nÃ©cessaires Ã  la crÃ©ation d'un paiement."""

    pass


class PaymentResponse(PaymentBase):
    """RÃ©ponse API d'un paiement."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    reference: str
    cashier_name: Optional[str] = None
    created_at: datetime

    @field_validator("cashier_name")
    @classmethod
    def validate_cashier_name(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)
