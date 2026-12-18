# -*- coding: utf-8 -*-
from datetime import date
from typing import Optional
from pydantic import BaseModel


class EmployeeCreate(BaseModel):
    nom: str
    prenom: str
    telephone: Optional[str] = None
    email: Optional[str] = None
    numero_compte: Optional[str] = None
    salaire_net: Optional[float] = None
    service_affecte: Optional[str] = None
    date_recrutee: Optional[date] = None
    is_active: bool = True


class EmployeeUpdate(BaseModel):
    nom: Optional[str] = None
    prenom: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None
    numero_compte: Optional[str] = None
    salaire_net: Optional[float] = None
    service_affecte: Optional[str] = None
    date_recrutee: Optional[date] = None
    is_active: Optional[bool] = None


class EmployeeResponse(BaseModel):
    id: int
    matricule: str
    nom: str
    prenom: str
    telephone: Optional[str] = None
    email: Optional[str] = None
    numero_compte: Optional[str] = None
    salaire_net: Optional[float] = None
    service_affecte: Optional[str] = None
    date_recrutee: Optional[date] = None
    is_active: bool

