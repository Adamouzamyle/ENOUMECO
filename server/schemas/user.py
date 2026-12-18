from datetime import datetime
from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
    field_validator,
)


ROLES_AUTORISES = {
    "administrateur",
    "utilisateur",
    "enseignant",
    "comptable",
}


def clean_text(value: Optional[str]) -> Optional[str]:
    """Supprime les espaces inutiles et refuse les textes vides."""

    if value is None:
        return None

    value = value.strip()

    if not value:
        raise ValueError(
            "La valeur texte ne peut pas Ãªtre vide."
        )

    return value


def validate_password(value: str) -> str:
    """VÃ©rifie les rÃ¨gles minimales du mot de passe."""

    value = value.strip()

    if len(value) < 6:
        raise ValueError(
            "Le mot de passe doit contenir au moins 6 caractÃ¨res."
        )

    return value


class UserBase(BaseModel):
    """DonnÃ©es communes d'un utilisateur."""

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
    )

    full_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
    )

    email: Optional[EmailStr] = None

    role: str = Field(
        default="utilisateur",
        max_length=50,
    )

    fonction: Optional[str] = Field(
        default="",
        max_length=100,
    )

    @field_validator("username", "full_name", "role")
    @classmethod
    def validate_text(cls, value: str) -> str:
        return clean_text(value)

    @field_validator("role")
    @classmethod
    def validate_role(cls, value: str) -> str:
        value = value.lower()

        if value not in ROLES_AUTORISES:
            raise ValueError(
                "Le rÃ´le fourni n'est pas autorisÃ©."
            )

        return value


class UserCreate(UserBase):
    """DonnÃ©es nÃ©cessaires Ã  la crÃ©ation d'un utilisateur."""

    password: str = Field(
        ...,
        min_length=6,
        max_length=128,
    )

    @field_validator("password")
    @classmethod
    def validate_password_field(cls, value: str) -> str:
        return validate_password(value)


class UserUpdate(BaseModel):
    """Mise Ã  jour partielle d'un utilisateur."""

    model_config = ConfigDict(
        extra="forbid",
    )

    full_name: Optional[str] = Field(
        default=None,
        min_length=2,
        max_length=100,
    )

    email: Optional[EmailStr] = None

    role: Optional[str] = Field(
        default=None,
        max_length=50,
    )

    is_active: Optional[bool] = None

    fonction: Optional[str] = Field(
        default=None,
        max_length=100,
    )

    password: Optional[str] = Field(
        default=None,
        min_length=6,
        max_length=128,
    )

    @field_validator("full_name", "role")
    @classmethod
    def validate_text(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        return clean_text(value)

    @field_validator("role")
    @classmethod
    def validate_role(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        if value is None:
            return None

        value = value.lower()

        if value not in ROLES_AUTORISES:
            raise ValueError(
                "Le rÃ´le fourni n'est pas autorisÃ©."
            )

        return value

    @field_validator("password")
    @classmethod
    def validate_password_field(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        if value is None:
            return None

        return validate_password(value)


class UserResponse(UserBase):
    """RÃ©ponse API d'un utilisateur."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    is_active: bool
    created_at: datetime
    last_login: Optional[datetime] = None


class UserLogin(BaseModel):
    """Identifiants de connexion."""

    model_config = ConfigDict(
        extra="forbid",
    )

    username: str = Field(
        ...,
        min_length=3,
        max_length=50,
    )

    password: str = Field(
        ...,
        min_length=1,
        max_length=128,
    )

    @field_validator("username")
    @classmethod
    def validate_username(cls, value: str) -> str:
        return clean_text(value)


class Token(BaseModel):
    """Jeton JWT retournÃ© aprÃ¨s authentification."""

    access_token: str
    token_type: str = "bearer"

