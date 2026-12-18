from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ClassCategoryBase(BaseModel):
    """Données communes d'une catégorie de classes."""

    nom: str = Field(
        ...,
        min_length=1,
        max_length=50,
    )

    is_active: bool = True

    @field_validator("nom")
    @classmethod
    def validate_nom(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Le nom de la catégorie est obligatoire."
            )

        return value


class ClassCategoryCreate(ClassCategoryBase):
    """Création d'une catégorie de classes."""

    pass


class ClassCategoryUpdate(BaseModel):
    """Modification partielle d'une catégorie de classes."""

    nom: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=50,
    )

    is_active: Optional[bool] = None

    @field_validator("nom")
    @classmethod
    def validate_nom(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError(
                "Le nom de la catégorie ne peut pas être vide."
            )

        return value


class ClassCategoryResponse(ClassCategoryBase):
    """Réponse API d'une catégorie de classes."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class SubjectCategoryBase(BaseModel):
    """Données communes d'une catégorie de matières."""

    nom: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )

    is_active: bool = True

    @field_validator("nom")
    @classmethod
    def validate_nom(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError(
                "Le nom de la catégorie est obligatoire."
            )

        return value


class SubjectCategoryCreate(SubjectCategoryBase):
    """Création d'une catégorie de matières."""

    pass


class SubjectCategoryUpdate(BaseModel):
    """Modification partielle d'une catégorie de matières."""

    nom: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    is_active: Optional[bool] = None

    @field_validator("nom")
    @classmethod
    def validate_nom(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError(
                "Le nom de la catégorie ne peut pas être vide."
            )

        return value


class SubjectCategoryResponse(SubjectCategoryBase):
    """Réponse API d'une catégorie de matières."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
