from sqlalchemy import Boolean, Column, Integer, String
from sqlalchemy.orm import relationship

from core.database import Base


class ClassCategory(Base):
    """Catégorie d'une classe : maternelle, primaire ou collège."""

    __tablename__ = "class_categories"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    nom = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

#     classes = relationship(
#         "Classroom",
#         back_populates="category",
#         passive_deletes=True,
#     )

    def __repr__(self) -> str:
        return f"<ClassCategory id={self.id} nom={self.nom!r}>"


class SubjectCategory(Base):
    """Catégorie d'une matière."""

    __tablename__ = "subject_categories"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    nom = Column(
        String(100),
        unique=True,
        nullable=False,
        index=True,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

    def __repr__(self) -> str:
        return f"<SubjectCategory id={self.id} nom={self.nom!r}>"

