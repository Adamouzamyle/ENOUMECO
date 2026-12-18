# -*- coding: utf-8 -*-
from core.database import Base
from sqlalchemy import Column, Integer, String, Float, DateTime
from sqlalchemy.sql import func


class Produit(Base):
    __tablename__ = "produits"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)
    reference = Column(String, nullable=True)
    prix_achat = Column(Float, nullable=True, default=0)
    prix_vente = Column(Float, nullable=True, default=0)
    quantite = Column(Integer, nullable=False, default=0)
    quantite_initiale = Column(Integer, nullable=False, default=0)
    date_expiration = Column(DateTime, nullable=True)
    date_enregistrement = Column(DateTime, server_default=func.now())
    montant_total = Column(Float, nullable=True, default=0)
    type_produit = Column(String, nullable=True)


class ProduitEnoumeco(Base):
    __tablename__ = "produits_enoumeco"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)
    reference = Column(String, nullable=True)
    prix_achat = Column(Float, nullable=True, default=0)
    quantite = Column(Integer, nullable=False, default=0)
    montant_total = Column(Float, nullable=True, default=0)
    type_produit = Column(String, nullable=True)
    date_expiration = Column(DateTime, nullable=True)
    date_enregistrement = Column(DateTime, server_default=func.now())

