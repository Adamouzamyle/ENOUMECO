from datetime import datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


CODES_QUALITATIFS = {"A", "B", "C", "E"}


def clean_text(value: Optional[str]) -> Optional[str]:
    """Nettoie une chaÃ®ne facultative."""

    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    return value


def validate_value_or_code(
    *,
    value: Optional[float],
    code: Optional[str],
) -> None:
    """VÃ©rifie qu'une Ã©valuation possÃ¨de value ou code, mais pas les deux."""

    has_value = value is not None
    has_code = bool(code and code.strip())

    if has_value == has_code:
        raise ValueError(
            "Une Ã©valuation doit contenir soit value, soit code, "
            "mais jamais les deux."
        )


class StudentEvaluationBase(BaseModel):
    """DonnÃ©es communes d'une Ã©valuation d'Ã©lÃ¨ve."""

    student_id: int = Field(
        ...,
        gt=0,
    )

    classe_id: int = Field(
        ...,
        gt=0,
    )

    subject_id: int = Field(
        ...,
        gt=0,
    )

    school_year_id: int = Field(
        ...,
        gt=0,
    )

    bimestre: int = Field(
        ...,
        ge=1,
        le=5,
    )

    value: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    code: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20,
    )

    appreciation: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    rule_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    commentaire: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    @field_validator("code", "appreciation", "commentaire")
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)

    @model_validator(mode="after")
    def validate_evaluation_value(self):
        validate_value_or_code(
            value=self.value,
            code=self.code,
        )

        return self


class StudentEvaluationCreate(StudentEvaluationBase):
    """DonnÃ©es nÃ©cessaires Ã  la crÃ©ation d'une Ã©valuation."""

    pass


class StudentEvaluationUpdate(BaseModel):
    """
    Mise Ã  jour partielle d'une Ã©valuation.

    La cohÃ©rence finale entre value et code doit Ãªtre vÃ©rifiÃ©e
    par le service aprÃ¨s fusion avec la valeur existante.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    value: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    code: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20,
    )

    appreciation: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    rule_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    commentaire: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    is_active: Optional[bool] = None

    @field_validator("code", "appreciation", "commentaire")
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class StudentEvaluationResponse(StudentEvaluationBase):
    """RÃ©ponse API d'une Ã©valuation."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    student_nom: Optional[str] = None
    student_prenom: Optional[str] = None
    student_matricule: Optional[str] = None
    classe_nom: Optional[str] = None
    subject_nom: Optional[str] = None


class BimestreEvaluationResponse(BaseModel):
    """Ã‰valuations d'un Ã©lÃ¨ve pour un bimestre."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    bimestre: int = Field(
        ...,
        ge=1,
        le=5,
    )

    evaluations: list[StudentEvaluationResponse] = Field(
        default_factory=list,
    )

    moyenne_generale: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    appreciation_generale: Optional[str] = Field(
        default=None,
        max_length=255,
    )


class BulletinResponse(BaseModel):
    """Bulletin complet d'un Ã©lÃ¨ve pour une annÃ©e scolaire."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    student_id: int = Field(
        ...,
        gt=0,
    )

    student_nom: str
    student_prenom: str
    student_matricule: str
    classe_nom: str
    school_year_libelle: str

    bimestres: list[BimestreEvaluationResponse] = Field(
        default_factory=list,
    )

    moyenne_annuelle: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    appreciation_annuelle: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    rang_classe: Optional[int] = Field(
        default=None,
        ge=1,
    )

    effectif_classe: Optional[int] = Field(
        default=None,
        ge=1,
    )
