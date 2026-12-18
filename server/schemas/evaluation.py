from typing import Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


def clean_text(value: Optional[str]) -> Optional[str]:
    """Nettoie une valeur texte et refuse les chaÃ®nes vides."""

    if value is None:
        return None

    value = value.strip()

    if not value:
        raise ValueError(
            "La valeur texte ne peut pas Ãªtre vide."
        )

    return value


class EvaluationTypeBase(BaseModel):
    """DonnÃ©es communes d'un ancien type d'Ã©valuation."""

    code: str = Field(
        ...,
        min_length=1,
        max_length=30,
    )

    nom: str = Field(
        ...,
        min_length=1,
        max_length=100,
    )

    description: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    is_active: bool = True

    @field_validator("code", "nom", "description")
    @classmethod
    def validate_text(cls, value: Optional[str]) -> Optional[str]:
        return clean_text(value)


class EvaluationTypeCreate(EvaluationTypeBase):
    pass


class EvaluationTypeUpdate(BaseModel):
    """Modification partielle d'un ancien type."""

    model_config = ConfigDict(
        extra="forbid",
    )

    code: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=30,
    )

    nom: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=100,
    )

    description: Optional[str] = Field(
        default=None,
        max_length=500,
    )

    is_active: Optional[bool] = None

    @field_validator("code", "nom", "description")
    @classmethod
    def validate_text(cls, value: Optional[str]) -> Optional[str]:
        return clean_text(value)


class EvaluationTypeResponse(EvaluationTypeBase):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class ClassEvaluationTypeBase(BaseModel):
    """Ancienne association classe-type d'Ã©valuation."""

    classe_id: int = Field(
        ...,
        gt=0,
    )

    evaluation_type_id: int = Field(
        ...,
        gt=0,
    )

    is_active: bool = True


class ClassEvaluationTypeCreate(ClassEvaluationTypeBase):
    pass


class ClassEvaluationTypeUpdate(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
    )

    evaluation_type_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    is_active: Optional[bool] = None


class ClassEvaluationTypeResponse(ClassEvaluationTypeBase):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class EvaluationRuleBase(BaseModel):
    """Ancienne rÃ¨gle numÃ©rique ou qualitative."""

    evaluation_type_id: int = Field(
        ...,
        gt=0,
    )

    note_min: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    note_max: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    code: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20,
    )

    appreciation: str = Field(
        ...,
        min_length=1,
        max_length=255,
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

    @field_validator("code", "appreciation", "description")
    @classmethod
    def validate_text(cls, value: Optional[str]) -> Optional[str]:
        return clean_text(value)

    @model_validator(mode="after")
    def validate_rule(self):
        validate_rule_values(
            note_min=self.note_min,
            note_max=self.note_max,
            code=self.code,
        )

        return self


class EvaluationRuleCreate(EvaluationRuleBase):
    pass


class EvaluationRuleUpdate(BaseModel):
    """
    Mise Ã  jour partielle.

    La validation de la combinaison finale doit Ãªtre effectuÃ©e
    dans le service aprÃ¨s fusion avec la ligne existante.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    evaluation_type_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    note_min: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    note_max: Optional[float] = Field(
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
        min_length=1,
        max_length=255,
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

    @field_validator("code", "appreciation", "description")
    @classmethod
    def validate_text(cls, value: Optional[str]) -> Optional[str]:
        return clean_text(value)


class EvaluationRuleResponse(EvaluationRuleBase):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int


class EvaluationRuleDetailResponse(BaseModel):
    """Ancienne rÃ¨gle avec les informations de son type."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    evaluation_type_id: int

    note_min: Optional[float] = None
    note_max: Optional[float] = None
    code: Optional[str] = None

    appreciation: str
    description: Optional[str] = None

    ordre: int = 0
    is_active: bool = True

    evaluation_type_code: Optional[str] = None
    evaluation_type_nom: Optional[str] = None


def validate_rule_values(
    *,
    note_min: Optional[float],
    note_max: Optional[float],
    code: Optional[str],
) -> None:
    """VÃ©rifie qu'une rÃ¨gle est numÃ©rique ou qualitative."""

    has_min = note_min is not None
    has_max = note_max is not None
    has_code = bool(code and code.strip())

    if has_min or has_max:
        if not has_min or not has_max:
            raise ValueError(
                "Une rÃ¨gle numÃ©rique doit contenir "
                "note_min et note_max."
            )

        if note_min > note_max:
            raise ValueError(
                "note_min ne peut pas Ãªtre supÃ©rieure Ã  note_max."
            )

        if has_code:
            raise ValueError(
                "Une rÃ¨gle numÃ©rique ne doit pas contenir de code."
            )

        return

    if not has_code:
        raise ValueError(
            "Une rÃ¨gle doit contenir une plage numÃ©rique "
            "ou un code qualitatif."
        )


class ClassEvaluationRuleBase(BaseModel):
    """Nouvelle rÃ¨gle directement associÃ©e Ã  une classe."""

    classe_id: int = Field(
        ...,
        gt=0,
    )

    code: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20,
    )

    note_min: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    note_max: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    appreciation: str = Field(
        ...,
        min_length=1,
        max_length=255,
    )

    ordre: int = Field(
        default=0,
        ge=0,
    )

    is_active: bool = True

    @field_validator("code", "appreciation")
    @classmethod
    def validate_text(cls, value: Optional[str]) -> Optional[str]:
        return clean_text(value)

    @model_validator(mode="after")
    def validate_class_rule(self):
        validate_rule_values(
            note_min=self.note_min,
            note_max=self.note_max,
            code=self.code,
        )

        return self


class ClassEvaluationRuleCreate(ClassEvaluationRuleBase):
    pass


class ClassEvaluationRuleUpdate(BaseModel):
    """
    Mise Ã  jour partielle d'une rÃ¨gle de classe.

    La rÃ¨gle complÃ¨te doit Ãªtre revalidÃ©e dans le service aprÃ¨s
    fusion avec les anciennes valeurs.
    """

    model_config = ConfigDict(
        extra="forbid",
    )

    classe_id: Optional[int] = Field(
        default=None,
        gt=0,
    )

    code: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=20,
    )

    note_min: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    note_max: Optional[float] = Field(
        default=None,
        ge=0,
        le=20,
    )

    appreciation: Optional[str] = Field(
        default=None,
        min_length=1,
        max_length=255,
    )

    ordre: Optional[int] = Field(
        default=None,
        ge=0,
    )

    is_active: Optional[bool] = None

    @field_validator("code", "appreciation")
    @classmethod
    def validate_text(cls, value: Optional[str]) -> Optional[str]:
        return clean_text(value)


class ClassEvaluationRuleResponse(ClassEvaluationRuleBase):
    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int
    classe_nom: Optional[str] = None
    categorie_classe: Optional[str] = None


class EvaluationSettingsResponse(BaseModel):
    """Ligne affichÃ©e dans l'onglet d'administration."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    id: int

    classe_id: int
    classe_nom: str

    categorie_classe: Optional[str] = None

    code: Optional[str] = None
    note_maternelle: Optional[str] = None

    note_min: Optional[float] = None
    note_max: Optional[float] = None

    appreciation: str

    ordre: int = 0
    is_active: bool = True


class ClassEvaluationConfigResponse(BaseModel):
    """Configuration complÃ¨te des rÃ¨gles d'une classe."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    classe_id: int
    classe_nom: str
    categorie_classe: Optional[str] = None

    rules: list[ClassEvaluationRuleResponse] = Field(
        default_factory=list,
    )
