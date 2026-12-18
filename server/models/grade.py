from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
)
from sqlalchemy.sql import func

from core.database import Base


class StudentEvaluation(Base):
    """
    Ã‰valuation d'un Ã©lÃ¨ve pour une matiÃ¨re et un bimestre.

    Ce modÃ¨le est destinÃ© en prioritÃ© aux classes de maternelle
    avec les valeurs A, B, C et E.

    La structure est volontairement suffisamment gÃ©nÃ©rale pour
    permettre l'Ã©volution future vers d'autres systÃ¨mes de notation.
    """

    __tablename__ = "student_evaluations"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    # Ã‰lÃ¨ve concernÃ©
    student_id = Column(
        Integer,
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Classe de l'Ã©lÃ¨ve au moment de l'Ã©valuation
    classe_id = Column(
        Integer,
        ForeignKey("classes.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # AnnÃ©e scolaire concernÃ©e
    school_year_id = Column(
        Integer,
        ForeignKey("school_years.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # MatiÃ¨re / discipline Ã©valuÃ©e
    subject_id = Column(
        Integer,
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    # Bimestre : 1 Ã  5
    bimestre = Column(
        Integer,
        nullable=False,
        index=True
    )

    # Valeur de l'Ã©valuation.
    #
    # Pour la maternelle :
    # A = Acquis
    # B = En cours d'acquisition
    # C = Ã€ renforcer
    # E = Non acquis
    #
    # String permet Ã©galement une Ã©volution future vers d'autres
    # systÃ¨mes de notation.
    valeur = Column(
        String(20),
        nullable=False
    )

    # ApprÃ©ciation associÃ©e Ã  la valeur au moment de la saisie.
    # Elle permet de conserver l'historique mÃªme si les paramÃ¨tres
    # d'apprÃ©ciation sont modifiÃ©s ultÃ©rieurement.
    appreciation = Column(
        String(250),
        nullable=True
    )

    # Observation facultative de l'enseignant.
    commentaire = Column(
        String(500),
        nullable=True
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    __table_args__ = (
        # Un Ã©lÃ¨ve ne peut avoir qu'une seule Ã©valuation
        # pour une matiÃ¨re donnÃ©e dans un bimestre
        # et une annÃ©e scolaire donnÃ©e.
        UniqueConstraint(
            "student_id",
            "school_year_id",
            "bimestre",
            "subject_id",
            name="uq_student_evaluation_bimestre_subject"
        ),

        # Les bulletins ENOUMECO utilisent 5 bimestres.
        CheckConstraint(
            "bimestre >= 1 AND bimestre <= 5",
            name="ck_student_evaluation_bimestre"
        ),
    )

    def __repr__(self):
        return (
            f"<StudentEvaluation("
            f"id={self.id}, "
            f"student_id={self.student_id}, "
            f"subject_id={self.subject_id}, "
            f"bimestre={self.bimestre}, "
            f"valeur='{self.valeur}'"
            f")>"
        )
