# -*- coding: utf-8 -*-

from typing import Any, Dict, List, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
)

def clean_text(value: Optional[str]) -> Optional[str]:
    """Supprime les espaces inutiles et refuse les textes vides."""
    if value is None:
        return None

    value = value.strip()

    if not value:
        raise ValueError(
            "La valeur textuelle ne peut pas Ãªtre vide."
        )

    return value


class SubjectBase(BaseModel):
    """DonnÃ©es communes d'une matiÃ¨re."""

    nom: str = Field(
        ...,
        min_length=1,
        max_length=150,
    )

    description: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    ordre: int = Field(
        default=0,
        ge=0,
    )

    is_active: bool = True

    @field_validator("nom")
    @classmethod
    def validate_nom(cls, value: str) -> str:
        return clean_text(value)

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class SubjectCreate(SubjectBase):
    """
    CrÃ©ation d'une matiÃ¨re.

    category_id reprÃ©sente la catÃ©gorie scolaire :
    1 = Maternelle, 2 = Primaire, 3 = CollÃ¨ge.

    class_id est le nom utilisÃ© par le client.
    classe_id est conservÃ© pour compatibilitÃ©.
    """

    category_id: Optional[int] = Field(
        default=None,
        gt=0,
        description=(
            "Identifiant de la catÃ©gorie scolaire."
        ),
    )

    class_id: Optional[int] = Field(
        default=None,
        gt=0,
        description="Identifiant de la classe associÃ©e.",
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
        description=(
            "Alias franÃ§ais de class_id, conservÃ© "
            "pour compatibilitÃ©."
        ),
    )

    coefficient: Optional[float] = Field(
        default=None,
        gt=0,
        description=(
            "Coefficient de la matiÃ¨re pour cette classe."
        ),
    )


class SubjectUpdate(BaseModel):
    """
    Modification d'une matiÃ¨re et, Ã©ventuellement,
    de son association avec une classe.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    nom: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=150,
    )

    description: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    ordre: Optional[int] = Field(
        default=None,
        ge=0,
    )

    is_active: Optional[bool] = None

    category_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    class_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    coefficient: Optional[float] = Field(
        default=None,
        gt=0,
    )

    @field_validator("nom")
    @classmethod
    def validate_nom(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)

    @field_validator("description")
    @classmethod
    def validate_description(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class SubjectResponse(SubjectBase):
    """RÃ©ponse API simple d'une matiÃ¨re."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class SubjectSettingsResponse(BaseModel):
    """
    MatiÃ¨re affichÃ©e dans ParamÃ©trage > MatiÃ¨res.

    Les champs class_id / class_nom sont utilisÃ©s par le
    client actuel. Les champs classe_id / classe_nom sont
    conservÃ©s comme alias de compatibilitÃ©.
    """

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    nom: str
    description: Optional[str] = None
    ordre: int = 0
    is_active: bool = True

    category_id: Optional[int] = None
    category_nom: Optional[str] = None

    class_subject_id: Optional[int] = None

    class_id: Optional[int] = None
    class_nom: Optional[str] = None

    classe_id: Optional[int] = None
    classe_nom: Optional[str] = None

    coefficient: Optional[float] = None

    # Liste de toutes les associations classeâ€“matiÃ¨re
    classes: List[Dict[str, Any]] = []


class ClassSubjectBase(BaseModel):
    """Association entre une classe et une matiÃ¨re."""

    classe_id: int = Field(
        ...,
        gt=0,
    )

    subject_id: int = Field(
        ...,
        gt=0,
    )

    ordre: int = Field(
        default=0,
        ge=0,
    )

    coefficient: float = Field(
        default=1.0,
        gt=0,
    )

    is_active: bool = True


class ClassSubjectCreate(ClassSubjectBase):
    """CrÃ©ation d'une association classe-matiÃ¨re."""

    pass


class ClassSubjectUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    ordre: Optional[int] = Field(
        default=None,
        ge=0,
    )

    coefficient: Optional[float] = Field(
        default=None,
        gt=0,
    )

    is_active: Optional[bool] = None
    
class ClassSubjectResponse(ClassSubjectBase):
    """RÃ©ponse API d'une association classe-matiÃ¨re."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class ClassSubjectDetailResponse(BaseModel):
    """Association classe-matiÃ¨re avec informations dÃ©taillÃ©es."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    classe_id: int
    subject_id: int

    ordre: int = 0
    coefficient: float = 1.0
    is_active: bool = True

    classe_nom: Optional[str] = None
    subject_nom: Optional[str] = None
    subject_description: Optional[str] = None
