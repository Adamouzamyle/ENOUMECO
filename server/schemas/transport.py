# -*- coding: utf-8 -*-
from datetime import date
from typing import Optional
from pydantic import BaseModel


class TransportAbonnementCreate(BaseModel):
    eleve_nom_prenom: str
    matricule: Optional[str] = None
    bus_affecte: Optional[str] = None
    classe_id: Optional[int] = None
    school_year_id: Optional[int] = None
    lieu_residence: Optional[str] = None
    telephone_parents: Optional[str] = None
    frais_transport: Optional[float] = 0


class TransportAbonnementUpdate(BaseModel):
    eleve_nom_prenom: Optional[str] = None
    matricule: Optional[str] = None
    bus_affecte: Optional[str] = None
    classe_id: Optional[int] = None
    school_year_id: Optional[int] = None
    lieu_residence: Optional[str] = None
    telephone_parents: Optional[str] = None
    frais_transport: Optional[float] = None


class TransportPaiementCreate(BaseModel):
    abonnement_id: int
    mois: str
    date_paiement: Optional[date] = None
    montant: Optional[float] = 0


class BusCreate(BaseModel):
    immatriculation: str
    chauffeur: str
    telephone: Optional[str] = None
    date_edition_assurance: Optional[date] = None
    date_expiration_assurance: Optional[date] = None
    date_edition_visite: Optional[date] = None
    date_expiration_visite: Optional[date] = None
    frais_assurance: Optional[float] = None
    date_operation_assurance: Optional[date] = None
    frais_visite: Optional[float] = None
    date_operation_visite: Optional[date] = None


class BusUpdate(BaseModel):
    immatriculation: Optional[str] = None
    chauffeur: Optional[str] = None
    telephone: Optional[str] = None
    date_edition_assurance: Optional[date] = None
    date_expiration_assurance: Optional[date] = None
    date_edition_visite: Optional[date] = None
    date_expiration_visite: Optional[date] = None
    frais_assurance: Optional[float] = None
    date_operation_assurance: Optional[date] = None
    frais_visite: Optional[float] = None
    date_operation_visite: Optional[date] = None


class BusResponse(BaseModel):
    id: int
    immatriculation: str
    chauffeur: str
    telephone: Optional[str] = None
    date_edition_assurance: Optional[date] = None
    date_expiration_assurance: Optional[date] = None
    date_edition_visite: Optional[date] = None
    date_expiration_visite: Optional[date] = None


class CarburantBusCreate(BaseModel):
    bus_id: int
    volume_litres: Optional[float] = None
    kilometrage: Optional[float] = None
    frais_carburant: Optional[float] = None
    derniere_recharge: Optional[date] = None
    montant_carburant: Optional[float] = None


class MecaniqueBusCreate(BaseModel):
    bus_id: int
    signalisation_panne: Optional[str] = None
    date_dernier_vidange: Optional[date] = None
    montant_vidange: Optional[float] = None
    frais_mecanicien: Optional[float] = None
    date_intervention: Optional[date] = None
    achat_piece: Optional[str] = None
    quantite_piece: Optional[int] = None
    prix_unitaire: Optional[float] = None
    montant_total_pieces: Optional[float] = None

# Resolution des references forward Pydantic
for _modele in (
    "BusCreate", "BusUpdate", "BusResponse",
    "CarburantBusCreate", "MecaniqueBusCreate",
):
    _cls = globals().get(_modele)
    if _cls is not None:
        try:
            _cls.model_rebuild()
        except Exception:
            pass

