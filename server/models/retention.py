from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    func,
)
from core.database import Base


class RetentionPonctualite(Base):
    __tablename__ = (
        "retentions_ponctualites"
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )
    matricule = Column(
        String,
        nullable=False,
    )
    nom_prenom = Column(
        String,
        nullable=True,
    )
    fonction = Column(
        String,
        nullable=True,
    )
    nombre_heures = Column(
        String,
        nullable=True,
    )
    retenu_minute_heure = Column(
        Float,
        nullable=True,
        default=0,
    )
    retenu_absence = Column(
        Float,
        nullable=True,
        default=0,
    )
    salaire_base = Column(
        Float,
        nullable=True,
        default=0,
    )
    date = Column(
        DateTime,
        server_default=func.now(),
    )
    journee = Column(
        String,
        nullable=True,
        default="Une seule",
    )


class EvaluationPonctualite(Base):
    __tablename__ = (
        "evaluations_ponctualites"
    )

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )
    matricule = Column(
        String, nullable=False
    )
    nom_prenom = Column(
        String, nullable=True
    )
    fonction = Column(
        String, nullable=True
    )
    salaire_base = Column(
        Float, nullable=True,
        default=0,
    )
    date = Column(
        DateTime,
        server_default=func.now(),
    )
    retenu_minute_heure = Column(
        Float, nullable=True,
        default=0,
    )
    cumulation_totale = Column(
        Float, nullable=True,
        default=0,
    )
    absence_justifiee = Column(
        Boolean, nullable=True,
        default=False,
    )
    retenu_absence = Column(
        Float, nullable=True,
        default=0,
    )
    retenu_retard = Column(
        Float, nullable=True,
        default=0,
    )
    salaire_net = Column(
        Float, nullable=True,
        default=0,
    )
    est_supprime = Column(
        Integer,
        nullable=True,
        default=0,
    )
    heure_entree_lundi = Column(
        String, nullable=True
    )
    heure_sortie_lundi = Column(
        String, nullable=True
    )
    minutes_lundi = Column(
        Float, nullable=True,
        default=0,
    )
    heure_entree_mardi = Column(
        String, nullable=True
    )
    heure_sortie_mardi = Column(
        String, nullable=True
    )
    minutes_mardi = Column(
        Float, nullable=True,
        default=0,
    )
    heure_entree_mercredi = Column(
        String, nullable=True
    )
    heure_sortie_mercredi = Column(
        String, nullable=True
    )
    minutes_mercredi = Column(
        Float, nullable=True,
        default=0,
    )
    heure_entree_jeudi = Column(
        String, nullable=True
    )
    heure_sortie_jeudi = Column(
        String, nullable=True
    )
    minutes_jeudi = Column(
        Float, nullable=True,
        default=0,
    )
    heure_entree_vendredi = Column(
        String, nullable=True
    )
    heure_sortie_vendredi = Column(
        String, nullable=True
    )
    minutes_vendredi = Column(
        Float, nullable=True,
        default=0,
    )


class ZktecoPointage(Base):
    __tablename__ = "zkteco_pointages"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )
    matricule = Column(
        String,
        nullable=False,
        index=True,
    )
    date_pointage = Column(
        DateTime,
        nullable=False,
        index=True,
    )
    heure = Column(
        DateTime,
        nullable=False,
    )
    type_pointage = Column(
        String,
        nullable=True,
    )

