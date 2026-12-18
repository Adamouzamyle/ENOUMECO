from datetime import date, datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


def clean_text(value: Optional[str]) -> Optional[str]:
    """Supprime les espaces inutiles et refuse les chaÃ®nes vides."""

    if value is None:
        return None

    value = value.strip()

    if not value:
        raise ValueError(
            "La valeur texte ne peut pas Ãªtre vide."
        )

    return value


class StudentClassResponse(BaseModel):
    """Classe associÃ©e Ã  un Ã©lÃ¨ve."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    nom: str
    ordre: int = 0
    is_active: bool = True
    niveau: Optional[str] = None


class StudentSchoolYearResponse(BaseModel):
    """AnnÃ©e scolaire associÃ©e Ã  un Ã©lÃ¨ve."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    libelle: str
    date_debut: Optional[date] = None
    date_fin: Optional[date] = None
    is_active: bool = True


class StudentBase(BaseModel):
    """DonnÃ©es communes d'un Ã©lÃ¨ve."""

    nom: str = Field(
        ...,
        min_length=2,
        max_length=50,
    )

    prenom: str = Field(
        ...,
        min_length=2,
        max_length=50,
    )

    date_naissance: Optional[date] = None

    lieu_naissance: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    sexe: Optional[str] = Field(
        default=None,
        max_length=10,
    )

    arret_cours: Optional[bool] = None

    adresse: Optional[str] = Field(
        default=None,
        max_length=200,
    )

    parent_full_name: Optional[str] = Field(
        default=None,
        max_length=150,
    )

    telephone_parent_a: Optional[str] = Field(
        default=None,
        max_length=20,
    )

    telephone_parent_b: Optional[str] = Field(
        default=None,
        max_length=20,
    )

    whatsapp_parent: Optional[str] = Field(
        default=None,
        max_length=20,
    )

    etablissement_origine: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    school_year_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    photo: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    remise: int = Field(
        default=0,
        ge=0,
        le=100,
    )

    garderie: int = Field(
        default=0,
        ge=0,
    )

    garderie_inclus: bool = False

    @field_validator(
        "nom",
        "prenom",
        "lieu_naissance",
        "sexe",
        "adresse",
        "telephone_parent_a",
        "telephone_parent_b",
        "whatsapp_parent",
        "etablissement_origine",
        "photo",
        "parent_full_name",
    )
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class StudentCreate(StudentBase):
    """
    CrÃ©ation d'un Ã©lÃ¨ve.

    Le matricule est gÃ©nÃ©rÃ© par le service si l'application
    utilise une numÃ©rotation automatique.
    """

    pass


class StudentUpdate(BaseModel):
    """Mise Ã  jour partielle d'un Ã©lÃ¨ve."""

    model_config = ConfigDict(
        extra="forbid",
    )

    parent_full_name: Optional[str] = Field(
        default=None,
        max_length=150,
    )

    remise: Optional[int] = Field(
        default=None,
        ge=0,
        le=100,
    )

    garderie: Optional[int] = Field(
        default=None,
        ge=0,
    )

    garderie_inclus: Optional[bool] = None

    arret_cours: Optional[bool] = None

    nom: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=50,
    )

    prenom: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=50,
    )

    date_naissance: Optional[date] = None

    lieu_naissance: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    sexe: Optional[str] = Field(
        default=None,
        max_length=10,
    )

    adresse: Optional[str] = Field(
        default=None,
        max_length=200,
    )

    telephone_parent_a: Optional[str] = Field(
        default=None,
        max_length=20,
    )

    telephone_parent_b: Optional[str] = Field(
        default=None,
        max_length=20,
    )

    whatsapp_parent: Optional[str] = Field(
        default=None,
        max_length=20,
    )

    etablissement_origine: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    school_year_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    photo: Optional[str] = Field(
        default=None,
        max_length=255,
    )

    is_active: Optional[bool] = None

    @field_validator(
        "nom",
        "prenom",
        "lieu_naissance",
        "sexe",
        "adresse",
        "telephone_parent_a",
        "telephone_parent_b",
        "whatsapp_parent",
        "etablissement_origine",
        "photo",
        "parent_full_name",
    )
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)


class StudentResponse(StudentBase):
    """RÃ©ponse API complÃ¨te d'un Ã©lÃ¨ve."""

    mode_paiement: Optional[str] = None

    coranique_inclus: bool = False
    garderie: int = 0
    garderie_inclus: bool = False

    remise_50: bool = False
    remise_verrouillee: bool = True

    ecolage_final: float = 0.0

    # CODE ELEVE RESPONSE
    code: Optional[str] = None
    codes_historique: list[str] = []
    classes_historique: list[str] = []
    annees_historique: list[str] = []
    historique: list[dict] = []
    code_actif_id: Optional[int] = None
    code_actif: Optional[dict] = None

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    matricule: str
    is_active: bool
    created_at: datetime
    updated_at: Optional[datetime] = None

    classe: Optional[StudentClassResponse] = None
    school_year: Optional[StudentSchoolYearResponse] = None
