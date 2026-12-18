# -*- coding: utf-8 -*-
from sqlalchemy import Boolean, Column, Date, Float, Integer, String
from core.database import Base


class Employee(Base):
    __tablename__ = "employees"

    id = Column(Integer, primary_key=True, index=True)
    matricule = Column(String, unique=True, index=True, nullable=False)
    nom = Column(String, nullable=False)
    prenom = Column(String, nullable=False)
    telephone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    numero_compte = Column(String, nullable=True)
    salaire_net = Column(Float, nullable=True)
    service_affecte = Column(String, nullable=True)
    date_recrutee = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True)

