# -*- coding: utf-8 -*-
from sqlalchemy import Column, Date, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.sql import func
from core.database import Base


class TransportAbonnement(Base):
    __tablename__ = "transport_abonnements"

    id = Column(Integer, primary_key=True, index=True)
    eleve_nom_prenom = Column(String, nullable=False)
    matricule = Column(String, nullable=True)
    bus_affecte = Column(String, nullable=True)
    classe_id = Column(Integer, nullable=True)
    school_year_id = Column(Integer, nullable=True)
    lieu_residence = Column(String, nullable=True)
    telephone_parents = Column(String, nullable=True)
    frais_transport = Column(Float, nullable=True, default=0)
    created_at = Column(DateTime, server_default=func.now())


class TransportPaiement(Base):
    __tablename__ = "transport_paiements"

    id = Column(Integer, primary_key=True, index=True)
    abonnement_id = Column(Integer, nullable=False, index=True)
    mois = Column(String, nullable=False)
    date_paiement = Column(Date, nullable=True)
    montant = Column(Float, nullable=True, default=0)
    created_at = Column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("abonnement_id", "mois", name="uq_paiement_mois"),
    )


class Bus(Base):
    __tablename__ = "buses"

    id = Column(Integer, primary_key=True, index=True)
    immatriculation = Column(String, unique=True, index=True, nullable=False)
    chauffeur = Column(String, nullable=False)
    telephone = Column(String, nullable=True)
    date_edition_assurance = Column(Date, nullable=True)
    date_expiration_assurance = Column(Date, nullable=True)
    date_edition_visite = Column(Date, nullable=True)
    date_expiration_visite = Column(Date, nullable=True)
    frais_assurance = Column(Float, nullable=True)
    date_operation_assurance = Column(Date, nullable=True)
    frais_visite = Column(Float, nullable=True)
    date_operation_visite = Column(Date, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class CarburantBus(Base):
    __tablename__ = "transport_carburants"

    id = Column(Integer, primary_key=True, index=True)
    bus_id = Column(Integer, nullable=False, index=True)
    volume_litres = Column(Float, nullable=True)
    kilometrage = Column(Float, nullable=True)
    frais_carburant = Column(Float, nullable=True)
    derniere_recharge = Column(Date, nullable=True)
    montant_carburant = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())


class MecaniqueBus(Base):
    __tablename__ = "transport_mecaniques"

    id = Column(Integer, primary_key=True, index=True)
    bus_id = Column(Integer, nullable=False, index=True)
    signalisation_panne = Column(String, nullable=True)
    date_dernier_vidange = Column(Date, nullable=True)
    montant_vidange = Column(Float, nullable=True)
    frais_mecanicien = Column(Float, nullable=True)
    date_intervention = Column(Date, nullable=True)
    achat_piece = Column(String, nullable=True)
    quantite_piece = Column(Integer, nullable=True)
    prix_unitaire = Column(Float, nullable=True)
    montant_total_pieces = Column(Float, nullable=True)
    created_at = Column(DateTime, server_default=func.now())

