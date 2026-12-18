from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from core.database import Base


class StudentEvaluation(Base):
    """
    Évaluation d'un élève pour une matière, une classe,
    une année scolaire et un bimestre.

    Une évaluation est soit :

    - numérique : value est renseigné et code est NULL ;
    - qualitative : code est renseigné et value est NULL.
    """

    __tablename__ = "student_evaluations"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    student_id = Column(
        Integer,
        ForeignKey(
            "students.id",
            ondelete="CASCADE",
        ),
        nullable=False,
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

    subject_id = Column(
        Integer,
        ForeignKey(
            "subjects.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    school_year_id = Column(
        Integer,
        ForeignKey(
            "school_years.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    bimestre = Column(
        Integer,
        nullable=False,
        index=True,
    )

    value = Column(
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
        nullable=True,
    )

    rule_id = Column(
        Integer,
        ForeignKey(
            "class_evaluation_rules.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    commentaire = Column(
        String(500),
        nullable=True,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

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

#     student = relationship(
#         "Student",
#         back_populates="evaluations",
#     )

#     classe = relationship(
#         "Classroom",
#         back_populates="student_evaluations",
#     )

#     subject = relationship(
#         "Subject",
#         back_populates="evaluations",
#     )

#     school_year = relationship(
#         "SchoolYear",
#         back_populates="evaluations",
#     )

#     rule = relationship(
#         "ClassEvaluationRule",
#         back_populates="student_evaluations",
#     )

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "classe_id",
            "subject_id",
            "school_year_id",
            "bimestre",
            name="uq_student_evaluation",
        ),
        CheckConstraint(
            "bimestre >= 1 AND bimestre <= 5",
            name="ck_student_evaluation_bimestre",
        ),
        CheckConstraint(
            "value >= 0 AND value <= 20",
            name="ck_student_evaluation_value_range",
        ),
        CheckConstraint(
            """
            (
                value IS NOT NULL
                AND code IS NULL
            )
            OR
            (
                value IS NULL
                AND code IS NOT NULL
            )
            """,
            name="ck_student_evaluation_value_or_code",
        ),
    )

    def __repr__(self) -> str:
        if self.value is not None:
            result = f"value={self.value}"
        else:
            result = f"code={self.code!r}"

        return (
            f"<StudentEvaluation "
            f"id={self.id} "
            f"student_id={self.student_id} "
            f"subject_id={self.subject_id} "
            f"bimestre={self.bimestre} "
            f"{result}>"
        )

