from typing import Literal, Optional


from pydantic import BaseModel, ConfigDict, Field, field_validator



NiveauxAutorises = Literal["A", "B", "C", "D", "E"]



class ClassroomBase(BaseModel):
    """Données communes d'une classe."""


    nom: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )


    # OPTIONNEL
    category_id: Optional[int] = Field(
        default=None,
        gt=0,
    )


    ordre: int = Field(
        default=0,
        ge=0,
    )


    is_active: bool = True


    niveau: Optional[NiveauxAutorises] = None


    @field_validator("nom")
    @classmethod
    def validate_nom(cls, value: str) -> str:
        value = value.strip()


        if not value:
            raise ValueError("Le nom de la classe est obligatoire.")


        return value



class ClassroomCreate(ClassroomBase):
    """Données nécessaires à la création d'une classe."""


    pass



class ClassroomUpdate(BaseModel):
    """Données modifiables d'une classe."""


    nom: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
    )


    category_id: Optional[int] = Field(
        default=None,
        gt=0,
    )


    ordre: Optional[int] = Field(
        default=None,
        ge=0,
    )


    is_active: Optional[bool] = None


    niveau: Optional[NiveauxAutorises] = None


    @field_validator("nom")
    @classmethod
    def validate_nom(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None


        value = value.strip()


        if not value:
            raise ValueError("Le nom de la classe ne peut pas être vide.")


        return value



class ClassroomResponse(BaseModel):
    """Réponse API représentant une classe."""


    model_config = ConfigDict(
        from_attributes=True,
    )


    id: int
    nom: str
    category_id: Optional[int] = None  # ← OPTIONNEL
    ordre: int
    is_active: bool
    niveau: Optional[NiveauxAutorises] = None
    category_nom: Optional[str] = None


    @classmethod
    def from_orm_with_category(
        cls,
        classroom,
    ) -> "ClassroomResponse":
        category = getattr(classroom, "category", None)


        return cls(
            id=classroom.id,
            nom=classroom.nom,
            category_id=classroom.category_id,
            ordre=classroom.ordre,
            is_active=classroom.is_active,
            niveau=getattr(classroom, "niveau", None),
            category_nom=category.nom if category else None,
        )
