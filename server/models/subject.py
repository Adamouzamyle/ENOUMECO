# -*- coding: utf-8 -*-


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



class Subject(Base):
    """Matière ou discipline enseignée."""


    __tablename__ = "subjects"


    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )


    nom = Column(
        String(150),
        nullable=False,
        index=True,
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


    category_id = Column(
        Integer,
        ForeignKey('subject_categories.id', ondelete='SET NULL'),
        nullable=True,
    )


    class_subjects = relationship(
        "ClassSubject",
        back_populates="subject",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


    def __repr__(self) -> str:
        return f"<Subject id={self.id} nom={self.nom!r}>"



class ClassSubject(Base):
    """Association entre une classe et une matière."""


    __tablename__ = "class_subjects"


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


    subject_id = Column(
        Integer,
        ForeignKey(
            "subjects.id",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )


    ordre = Column(
        Integer,
        default=0,
        nullable=False,
    )


    coefficient = Column(
        Float,
        default=1.0,
        nullable=False,
    )


    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )


    subject = relationship(
        "Subject",
        back_populates="class_subjects",
    )


    __table_args__ = (
        UniqueConstraint(
            "classe_id",
            "subject_id",
            name="uq_class_subject",
        ),
        CheckConstraint(
            "coefficient > 0",
            name="ck_class_subject_coefficient_positive",
        ),
        CheckConstraint(
            "ordre >= 0",
            name="ck_class_subject_ordre_positive",
        ),
    )


    def __repr__(self) -> str:
        return (
            f"<ClassSubject "
            f"id={self.id} "
            f"classe_id={self.classe_id} "
            f"subject_id={self.subject_id} "
            f"coefficient={self.coefficient}>"
        )
