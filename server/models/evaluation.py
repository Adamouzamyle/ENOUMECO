from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from core.database import Base


class EvaluationType(Base):
    """
    Ancien type d'évaluation.

    Conservé uniquement pour la compatibilité avec les anciennes données.
    """

    __tablename__ = "evaluation_types"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    code = Column(
        String(30),
        unique=True,
        nullable=False,
        index=True,
    )

    nom = Column(
        String(100),
        nullable=False,
    )

    description = Column(
        String(500),
        nullable=True,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

#     classes = relationship(
#         "ClassEvaluationType",
#         back_populates="evaluation_type",
#         cascade="all, delete-orphan",
#         passive_deletes=True,
#     )

#     rules = relationship(
#         "EvaluationRule",
#         back_populates="evaluation_type",
#         cascade="all, delete-orphan",
#         passive_deletes=True,
#     )

    def __repr__(self) -> str:
        return (
            f"<EvaluationType "
            f"id={self.id} "
            f"code={self.code!r} "
            f"nom={self.nom!r}>"
        )


class ClassEvaluationType(Base):
    """
    Ancienne association entre une classe et un type d'évaluation.
    """

    __tablename__ = "class_evaluation_types"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    classe_id = Column(
        Integer,
        ForeignKey(
            "classes.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    evaluation_type_id = Column(
        Integer,
        ForeignKey(
            "evaluation_types.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

#     classe = relationship(
#         "Classroom",
#         back_populates="legacy_evaluation_types",
#     )

#     evaluation_type = relationship(
#         "EvaluationType",
#         back_populates="classes",
#     )

    __table_args__ = (
        UniqueConstraint(
            "classe_id",
            "evaluation_type_id",
            name="uq_class_evaluation_type",
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<ClassEvaluationType "
            f"id={self.id} "
            f"classe_id={self.classe_id} "
            f"evaluation_type_id={self.evaluation_type_id}>"
        )


class EvaluationRule(Base):
    """
    Ancienne règle liée à EvaluationType.

    Conservée uniquement pour la compatibilité avec les anciennes données.
    """

    __tablename__ = "evaluation_rules"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    evaluation_type_id = Column(
        Integer,
        ForeignKey(
            "evaluation_types.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    note_min = Column(
        Float,
        nullable=True,
    )

    note_max = Column(
        Float,
        nullable=True,
    )

    code = Column(
        String(20),
        nullable=True,
        index=True,
    )

    appreciation = Column(
        String(255),
        nullable=False,
    )

    description = Column(
        String(500),
        nullable=True,
    )

    ordre = Column(
        Integer,
        default=0,
        nullable=False,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

#     evaluation_type = relationship(
#         "EvaluationType",
#         back_populates="rules",
#     )

    __table_args__ = (
        CheckConstraint(
            "ordre >= 0",
            name="ck_evaluation_rule_ordre_positive",
        ),
        CheckConstraint(
            """
            (
                note_min IS NOT NULL
                AND note_max IS NOT NULL
                AND note_min <= note_max
                AND code IS NULL
            )
            OR
            (
                note_min IS NULL
                AND note_max IS NULL
                AND code IS NOT NULL
            )
            """,
            name="ck_evaluation_rule_type",
        ),
    )

    def __repr__(self) -> str:
        if self.code:
            return (
                f"<EvaluationRule "
                f"id={self.id} "
                f"code={self.code!r} "
                f"appreciation={self.appreciation!r}>"
            )

        return (
            f"<EvaluationRule "
            f"id={self.id} "
            f"range={self.note_min}-{self.note_max} "
            f"appreciation={self.appreciation!r}>"
        )


class ClassEvaluationRule(Base):
    """
    Nouvelle règle directement associée à une classe.

    Une règle peut être :

    - qualitative : code renseigné, sans plage numérique ;
    - numérique : note_min et note_max renseignés, sans code.
    """

    __tablename__ = "class_evaluation_rules"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    classe_id = Column(
        Integer,
        ForeignKey(
            "classes.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    code = Column(
        String(20),
        nullable=True,
        index=True,
    )

    note_min = Column(
        Float,
        nullable=True,
    )

    note_max = Column(
        Float,
        nullable=True,
    )

    appreciation = Column(
        String(255),
        nullable=False,
    )

    ordre = Column(
        Integer,
        default=0,
        nullable=False,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

#     classe = relationship(
#         "Classroom",
#         back_populates="evaluation_rules",
#     )

#     student_evaluations = relationship(
#         "StudentEvaluation",
#         back_populates="rule",
#         passive_deletes=True,
#     )

    __table_args__ = (
        CheckConstraint(
            "ordre >= 0",
            name="ck_class_evaluation_rule_ordre_positive",
        ),
        CheckConstraint(
            """
            (
                note_min IS NOT NULL
                AND note_max IS NOT NULL
                AND note_min <= note_max
                AND code IS NULL
            )
            OR
            (
                note_min IS NULL
                AND note_max IS NULL
                AND code IS NOT NULL
            )
            """,
            name="ck_class_evaluation_rule_type",
        ),
        UniqueConstraint(
            "classe_id",
            "code",
            name="uq_class_evaluation_rule_class_code",
        ),
    )

    def __repr__(self) -> str:
        if self.code:
            return (
                f"<ClassEvaluationRule "
                f"id={self.id} "
                f"classe_id={self.classe_id} "
                f"code={self.code!r} "
                f"appreciation={self.appreciation!r}>"
            )

        return (
            f"<ClassEvaluationRule "
            f"id={self.id} "
            f"classe_id={self.classe_id} "
            f"range={self.note_min}-{self.note_max} "
            f"appreciation={self.appreciation!r}>"
        )


# ============================================================
# ÉCOLAGE
# ============================================================

from sqlalchemy import (
    Column, Integer, Float, String, ForeignKey, DateTime, func,
)


class EcolageRule(Base):
    """Règle d'écolage : montant par classe et mode de paiement."""

    __tablename__ = "ecolage_rules"

    id = Column(Integer, primary_key=True, index=True)

    classe_id = Column(
        Integer,
        ForeignKey("classes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    mode_paiement = Column(String(20), nullable=False)

    montant = Column(Float, nullable=False)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    def __repr__(self):
        return (
            f"<EcolageRule id={self.id} "
            f"classe_id={self.classe_id} "
            f"mode={self.mode_paiement!r} "
            f"montant={self.montant}>"
        )


# ============================================================
# PAIEMENTS DES ÉLÈVES (MOIS SCOLAIRES)
# ============================================================

class StudentPayment(Base):
    """Paiement d'un mois scolaire pour un élève."""

    __tablename__ = "student_payments"
    remise = Column(Float, default=0.0)
    regularisation = Column(Float, default=0.0)

    id = Column(Integer, primary_key=True, index=True)

    student_id = Column(Integer, nullable=False, index=True)
    school_year_id = Column(Integer, nullable=True, index=True)
    classe_id = Column(Integer, nullable=True, index=True)

    mois = Column(String(20), nullable=False)
    montant = Column(Float, nullable=True)
    mode_paiement = Column(String(20), nullable=True)
    date_paiement = Column(String(10), nullable=True)

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


