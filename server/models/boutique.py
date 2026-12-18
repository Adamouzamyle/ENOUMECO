# -*- coding: utf-8 -*-
from core.database import Base
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.sql import func


class BoutiqueStock(Base):
    __tablename__ = "boutique_stock"

    id = Column(Integer, primary_key=True, index=True)
    produit = Column(String, nullable=False)
    quantite = Column(Integer, nullable=False, default=0)
    prix_achat = Column(Float, nullable=True, default=0)
    montant_total = Column(Float, nullable=True, default=0)
    school_year_id = Column(Integer, nullable=True)
    date_enregistrement = Column(DateTime, server_default=func.now())


class BoutiqueVente(Base):
    __tablename__ = "boutique_ventes"

    id = Column(Integer, primary_key=True, index=True)
    stock_id = Column(Integer, nullable=True)
    produit = Column(String, nullable=False)
    quantite_vendue = Column(Integer, nullable=False, default=0)
    montant = Column(Float, nullable=False, default=0.0)
    date_operation = Column(DateTime, server_default=func.now())
    date_vendue = Column(DateTime, server_default=func.now())
    utilisateur = Column(String, nullable=True)


class BoutiqueRecette(Base):
    __tablename__ = "boutique_recettes"

    id = Column(Integer, primary_key=True, index=True)
    montant = Column(Float, nullable=False, default=0.0)
    date_operation = Column(DateTime, server_default=func.now())
    utilisateur = Column(String, nullable=True)

