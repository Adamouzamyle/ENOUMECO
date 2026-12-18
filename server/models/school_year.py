from sqlalchemy import Boolean, Column, Date, Integer, String
from sqlalchemy.orm import relationship

from core.database import Base


class SchoolYear(Base):
    """Année scolaire de l'établissement."""

    __tablename__ = "school_years"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    libelle = Column(
        String(50),
        unique=True,
        nullable=False,
        index=True,
    )

    date_debut = Column(
        Date,
        nullable=True,
    )

    date_fin = Column(
        Date,
        nullable=True,
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )

#     students = relationship(
#         "Student",
#         back_populates="school_year",
#     )

#     evaluations = relationship(
#         "StudentEvaluation",
#         back_populates="school_year",
#         cascade="all, delete-orphan",
#         passive_deletes=True,
#     )

    def __repr__(self) -> str:
        return f"<SchoolYear id={self.id} libelle={self.libelle!r}>"

