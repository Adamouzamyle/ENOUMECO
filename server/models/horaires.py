# -*- coding: utf-8 -*-

from sqlalchemy import (
    Column,
    Integer,
    String,
)

from core.database import Base


class HorairesTravail(Base):
    __tablename__ = "horaires_travail"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )
    jour = Column(
        String,
        nullable=False,
    )
    heure_entree = Column(
        String,
        nullable=True,
    )
    heure_sortie = Column(
        String,
        nullable=True,
    )
    periode = Column(
        String,
        nullable=True,
    )

