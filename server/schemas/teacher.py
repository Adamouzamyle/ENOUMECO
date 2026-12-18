from datetime import date
# -*- coding: utf-8 -*-

from typing import List, Optional

from pydantic import BaseModel


class TeacherBase(BaseModel):
    nom: str
    prenom: str
    telephone: Optional[str] = None
    email: Optional[str] = None
    diplome_1: Optional[str] = None
    diplome_2: Optional[str] = None
    diplome_3: Optional[str] = None
    diplome_4: Optional[str] = None
    classe_id: Optional[int] = None
    classes_ids: Optional[List[int]] = None
    is_active: bool = True
    matieres: Optional[List[str]] = None
    matiere_id: Optional[int] = None
    matricule: Optional[str] = None


class TeacherCreate(TeacherBase):
    numero_compte: Optional[str] = None
    date_recrutee: Optional[date] = None
    salaire_net: Optional[float] = None

class TeacherUpdate(BaseModel):
    nom: Optional[str] = None
    prenom: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None
    numero_compte: Optional[str] = None
    date_recrutee: Optional[date] = None
    diplome_1: Optional[str] = None
    diplome_2: Optional[str] = None
    diplome_3: Optional[str] = None
    diplome_4: Optional[str] = None
    classe_id: Optional[int] = None
    classes_ids: Optional[List[int]] = None
    is_active: Optional[bool] = None
    matieres: Optional[List[str]] = None
    matiere_id: Optional[int] = None
    matricule: Optional[str] = None
    salaire_net: Optional[float] = None

class TeacherResponse(BaseModel):
    id: int
    matricule: str
    nom: str
    prenom: str
    telephone: Optional[str] = None
    email: Optional[str] = None
    numero_compte: Optional[str] = None
    date_recrutee: Optional[date] = None
    diplome_1: Optional[str] = None
    diplome_2: Optional[str] = None
    diplome_3: Optional[str] = None
    diplome_4: Optional[str] = None
    classe_id: Optional[int] = None
    classes_ids: Optional[List[int]] = None
    is_active: bool = True
    matieres: Optional[str] = None
    matiere_id: Optional[int] = None
    matricule: Optional[str] = None

    class Config:
        from_attributes = True
    salaire_net: Optional[float] = None

