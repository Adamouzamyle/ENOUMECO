import enum

from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from core.database import Base


class PaymentMode(str, enum.Enum):
    """Modes de paiement acceptés."""

    ESPECES = "Espèces"
    VIREMENT = "Virement"
    CHEQUE = "Chèque"
    AUTRE = "Autre"


class Payment(Base):
    """Paiement effectué pour un élève."""

    __tablename__ = "payments"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    reference = Column(
        String(20),
        unique=True,
        index=True,
        nullable=False,
    )

    student_id = Column(
        Integer,
        ForeignKey(
            "students.id",
            ondelete="RESTRICT",
        ),
        nullable=False,
        index=True,
    )

    amount = Column(
        Numeric(12, 2),
        nullable=False,
    )

    payment_mode = Column(
        Enum(
            PaymentMode,
            name="payment_mode_enum",
            values_callable=lambda enum_class: [
                item.value for item in enum_class
            ],
            native_enum=False,
            validate_strings=True,
        ),
        nullable=False,
        default=PaymentMode.ESPECES,
    )

    payment_date = Column(
        Date,
        nullable=False,
    )

    period = Column(
        String(50),
        nullable=True,
    )

    notes = Column(
        Text,
        nullable=True,
    )

    cashier_name = Column(
        String(100),
        nullable=True,
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

#     student = relationship(
#         "Student",
#         back_populates="payments",
#     )

    __table_args__ = (
        CheckConstraint(
            "amount > 0",
            name="ck_payment_amount_positive",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<Payment "
            f"id={self.id} "
            f"reference={self.reference!r} "
            f"amount={self.amount}>"
        )

