from datetime import date
from typing import Any, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)


def parse_date_string(value: Any) -> Any:
    """
    Convertit une date au format :

    - dd/MM/yyyy
    

    Les objets date sont conservÃ©s tels quels.
    Les valeurs vides deviennent None.
    """

    if value is None:
        return None

    if isinstance(value, date):
        return value

    if not isinstance(value, str):
        return value

    value = value.strip()

    if not value:
        return None

    for date_format in ("%d/%m/%Y", "%d-%m-%Y", "%Y-%m-%d"):
        try:
            return date.fromisoformat(value) if date_format == "%Y-%m-%d" else date.strptime(value, date_format)
        except ValueError:
            continue

    raise ValueError(
        "La date doit respecter le format DD/MM/YYYY "
        "ou YYYY-MM-DD."
    )


class SchoolYearBase(BaseModel):
    """DonnÃ©es communes d'une annÃ©e scolaire."""

    libelle: str = Field(
        ...,
        min_length=1,
        max_length=50,
    )

    date_debut: Optional[date] = None

    date_fin: Optional[date] = None

    is_active: bool = True

    @field_validator("libelle")
    @classmethod
    def validate_libelle(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Le libellÃ© de l'annÃ©e scolaire est obligatoire."
            )

        return value

    @field_validator("date_debut", "date_fin", mode="before")
    @classmethod
    def parse_dates(cls, value: Any) -> Any:
        return parse_date_string(value)

    @model_validator(mode="after")
    def validate_date_range(self):
        if (
            self.date_debut is not None
            and self.date_fin is not None
            and self.date_debut > self.date_fin
        ):
            raise ValueError(
                "La date de dÃ©but doit Ãªtre antÃ©rieure "
                "ou Ã©gale Ã  la date de fin."
            )

        return self


class SchoolYearCreate(SchoolYearBase):
    """DonnÃ©es nÃ©cessaires Ã  la crÃ©ation d'une annÃ©e scolaire."""

    pass


class SchoolYearUpdate(BaseModel):
    """DonnÃ©es modifiables d'une annÃ©e scolaire."""

    model_config = ConfigDict(
        extra="forbid",
    )

    libelle: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=50,
    )

    date_debut: Optional[date] = None

    date_fin: Optional[date] = None

    is_active: Optional[bool] = None

    @field_validator("libelle")
    @classmethod
    def validate_libelle(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError(
                "Le libellÃ© de l'annÃ©e scolaire ne peut pas Ãªtre vide."
            )

        return value

    @field_validator("date_debut", "date_fin", mode="before")
    @classmethod
    def parse_dates(cls, value: Any) -> Any:
        return parse_date_string(value)


class SchoolYearResponse(SchoolYearBase):
    """RÃ©ponse retournÃ©e par l'API."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int

    @field_serializer("date_debut", "date_fin", when_used="json")
    def serialize_dates(self, value: Optional[date]) -> Optional[str]:
        if value is None:
            return None
        return value.strftime("%d-%m-%Y")
