from datetime import date, datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


NOTES_AUTORISEES = {"A", "B", "C", "E"}
BIMESTRES_AUTORISES = {1, 2, 3, 4, 5}
TYPE_BULLETIN_AUTORISES = {"maternelle"}


def clean_text(value: Optional[str]) -> Optional[str]:
    """Nettoie une chaÃ®ne facultative."""

    if value is None:
        return None

    value = value.strip()

    if not value:
        return None

    return value


def valider_note(note: Optional[str]) -> Optional[str]:
    """Valide un code qualitatif A, B, C ou E."""

    note = clean_text(note)

    if note is None:
        return None

    note = note.upper()

    if note not in NOTES_AUTORISEES:
        raise ValueError(
            "La note doit Ãªtre A, B, C ou E."
        )

    return note


def valider_bimestre(bimestre: int) -> int:
    """VÃ©rifie que le bimestre est compris entre 1 et 5."""

    if bimestre not in BIMESTRES_AUTORISES:
        raise ValueError(
            "Le bimestre doit Ãªtre compris entre 1 et 5."
        )

    return bimestre


class BulletinClassResponse(BaseModel):
    """Classe affichÃ©e dans un bulletin."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    nom: str
    ordre: int = 0
    is_active: bool = True
    niveau: Optional[str] = None


class BulletinSchoolYearResponse(BaseModel):
    """AnnÃ©e scolaire affichÃ©e dans un bulletin."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    libelle: str
    date_debut: Optional[date] = None
    date_fin: Optional[date] = None
    is_active: bool = True


class BulletinStudentResponse(BaseModel):
    """Ã‰lÃ¨ve affichÃ© dans un bulletin."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    matricule: str
    nom: str
    prenom: str
    date_naissance: Optional[date] = None
    photo: Optional[str] = None


class BulletinEvaluationBase(BaseModel):
    """Ã‰valuation d'une compÃ©tence pour un bimestre."""

    competence: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    ordre: int = Field(
        default=0,
        ge=0,
    )

    bimestre: int = Field(
        ...,
        ge=1,
        le=5,
    )

    note: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    @field_validator("competence")
    @classmethod
    def validate_competence(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "La compÃ©tence est obligatoire."
            )

        return value

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: Optional[str]) -> Optional[str]:
        return valider_note(value)

    @field_validator("bimestre")
    @classmethod
    def validate_bimestre(cls, value: int) -> int:
        return valider_bimestre(value)


class BulletinEvaluationCreate(BulletinEvaluationBase):
    pass


class BulletinEvaluationUpdate(BaseModel):
    """Mise Ã  jour partielle d'une Ã©valuation de bulletin."""

    model_config = ConfigDict(
        extra="forbid",
    )

    competence: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    ordre: Optional[int] = Field(
        default=None,
        ge=0,
    )

    bimestre: Optional[int] = Field(
        default=None,
        ge=1,
        le=5,
    )

    note: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    @field_validator("competence")
    @classmethod
    def validate_competence(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        value = clean_text(value)

        if value is None:
            return None

        return value

    @field_validator("note")
    @classmethod
    def validate_note(cls, value: Optional[str]) -> Optional[str]:
        return valider_note(value)

    @field_validator("bimestre")
    @classmethod
    def validate_bimestre(
        cls,
        value: Optional[int],
    ) -> Optional[int]:
        if value is None:
            return None

        return valider_bimestre(value)


class BulletinEvaluationResponse(BulletinEvaluationBase):
    """RÃ©ponse d'une Ã©valuation de bulletin."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


class BulletinPeriodBase(BaseModel):
    """DonnÃ©es d'une pÃ©riode ou d'un bimestre."""

    bimestre: int = Field(
        ...,
        ge=1,
        le=5,
    )

    presence_effective: int = Field(
        default=0,
        ge=0,
    )

    absences: int = Field(
        default=0,
        ge=0,
    )

    presence_possible: int = Field(
        default=0,
        ge=0,
    )

    appreciation_responsable: Optional[str] = Field(
        default=None,
        max_length=1000,
    )

    visa_directeur: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    date_visa_directeur: Optional[date] = None

    signature_parents: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    date_signature_parents: Optional[date] = None

    @field_validator("bimestre")
    @classmethod
    def validate_bimestre(cls, value: int) -> int:
        return valider_bimestre(value)

    @field_validator(
        "appreciation_responsable",
        "visa_directeur",
        "signature_parents",
    )
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)

    @model_validator(mode="after")
    def validate_presences(self):
        if self.presence_effective > self.presence_possible:
            raise ValueError(
                "La prÃ©sence effective ne peut pas dÃ©passer "
                "la prÃ©sence possible."
            )

        return self


class BulletinPeriodCreate(BulletinPeriodBase):
    pass


class BulletinPeriodUpdate(BaseModel):
    """Mise Ã  jour partielle d'une pÃ©riode."""

    model_config = ConfigDict(
        extra="forbid",
    )

    bimestre: Optional[int] = Field(
        default=None,
        ge=1,
        le=5,
    )

    presence_effective: Optional[int] = Field(
        default=None,
        ge=0,
    )

    absences: Optional[int] = Field(
        default=None,
        ge=0,
    )

    presence_possible: Optional[int] = Field(
        default=None,
        ge=0,
    )

    appreciation_responsable: Optional[str] = Field(
        default=None,
        max_length=1000,
    )

    visa_directeur: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    date_visa_directeur: Optional[date] = None

    signature_parents: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    date_signature_parents: Optional[date] = None

    @field_validator("bimestre")
    @classmethod
    def validate_bimestre(
        cls,
        value: Optional[int],
    ) -> Optional[int]:
        if value is None:
            return None

        return valider_bimestre(value)

    @field_validator(
        "appreciation_responsable",
        "visa_directeur",
        "signature_parents",
    )
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class BulletinPeriodResponse(BulletinPeriodBase):
    """RÃ©ponse d'une pÃ©riode."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class BulletinFinalAssessmentBase(BaseModel):
    """Bilan qualitatif de fin d'annÃ©e."""

    socialisation: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    attitudes_scolaires: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    langage: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    decouverte_du_milieu: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    imagination_creativite: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    tari_hyat_langue_arabe: Optional[str] = Field(
        default=None,
        max_length=1,
    )

    appreciation_generale: Optional[str] = Field(
        default=None,
        max_length=2000,
    )

    @field_validator(
        "socialisation",
        "attitudes_scolaires",
        "langage",
        "decouverte_du_milieu",
        "imagination_creativite",
        "tari_hyat_langue_arabe",
    )
    @classmethod
    def validate_final_note(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return valider_note(value)

    @field_validator("appreciation_generale")
    @classmethod
    def validate_appreciation(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class BulletinFinalAssessmentCreate(
    BulletinFinalAssessmentBase
):
    pass


class BulletinFinalAssessmentUpdate(
    BulletinFinalAssessmentBase
):
    pass


class BulletinFinalAssessmentResponse(
    BulletinFinalAssessmentBase
):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class BulletinBase(BaseModel):
    """DonnÃ©es communes d'un bulletin."""

    student_id: int = Field(
        ...,
        gt=0,
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    school_year_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    type_bulletin: str = Field(
        default="maternelle",
        max_length=30,
    )

    nom_animatrice: Optional[str] = Field(
        default=None,
        max_length=150,
    )

    observations_generales: Optional[str] = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("type_bulletin")
    @classmethod
    def validate_type_bulletin(cls, value: str) -> str:
        value = value.strip().lower()

        if value not in TYPE_BULLETIN_AUTORISES:
            raise ValueError(
                "Le type de bulletin doit Ãªtre maternelle."
            )

        return value

    @field_validator(
        "nom_animatrice",
        "observations_generales",
    )
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class BulletinCreate(BulletinBase):
    """CrÃ©ation d'un bulletin complet."""

    evaluations: list[BulletinEvaluationCreate] = Field(
        default_factory=list,
    )

    periods: list[BulletinPeriodCreate] = Field(
        default_factory=list,
    )

    final_assessment: Optional[
        BulletinFinalAssessmentCreate
    ] = None


class BulletinUpdate(BaseModel):
    """Mise Ã  jour partielle d'un bulletin."""

    model_config = ConfigDict(
        extra="forbid",
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    school_year_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    type_bulletin: Optional[str] = Field(
        default=None,
        max_length=30,
    )

    nom_animatrice: Optional[str] = Field(
        default=None,
        max_length=150,
    )

    observations_generales: Optional[str] = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("type_bulletin")
    @classmethod
    def validate_type_bulletin(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        if value is None:
            return None

        value = value.strip().lower()

        if value not in TYPE_BULLETIN_AUTORISES:
            raise ValueError(
                "Le type de bulletin doit Ãªtre maternelle."
            )

        return value

    @field_validator(
        "nom_animatrice",
        "observations_generales",
    )
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class BulletinResponse(BulletinBase):
    """RÃ©ponse complÃ¨te d'un bulletin."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    student: Optional[BulletinStudentResponse] = None
    classe: Optional[BulletinClassResponse] = None
    school_year: Optional[BulletinSchoolYearResponse] = None

    evaluations: list[BulletinEvaluationResponse] = Field(
        default_factory=list,
    )

    periods: list[BulletinPeriodResponse] = Field(
        default_factory=list,
    )

    final_assessment: Optional[
        BulletinFinalAssessmentResponse
    ] = None


class BulletinListResponse(BaseModel):
    """RÃ©ponse simplifiÃ©e d'un bulletin."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    student_id: int
    classe_id: Optional[int] = None
    school_year_id: Optional[int] = None
    type_bulletin: str
    nom_animatrice: Optional[str] = None

    student: Optional[BulletinStudentResponse] = None
    classe: Optional[BulletinClassResponse] = None
    school_year: Optional[BulletinSchoolYearResponse] = None
