# -*- coding: utf-8 -*-

from sqlalchemy import Column, Date, Integer, String, Boolean, Float


from core.database import Base


class Teacher(Base):
    __tablename__ = "teachers"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)
    prenom = Column(String, nullable=False)
    telephone = Column(String, nullable=True)
    email = Column(String, nullable=True)
    numero_compte = Column(String, nullable=True)
    date_recrutee = Column(Date, nullable=True)
    salaire_net = Column(Float, nullable=True)  # Salaire net en KMF
    diplome_1 = Column(String, nullable=True)
    diplome_2 = Column(String, nullable=True)
    diplome_3 = Column(String, nullable=True)
    diplome_4 = Column(String, nullable=True)
    classe_id = Column(Integer, nullable=True)
    is_active = Column(Boolean, default=True)
    matieres = Column(String, nullable=True)  # ex: "FranÃ§ais,MathÃ©matique"
    matiere_id = Column(Integer, nullable=True)
    matricule = Column(String, unique=True, index=True, nullable=False)


class TeacherClass(Base):
    __tablename__ = "teacher_classes"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, nullable=False, index=True)
    classe_id = Column(Integer, nullable=False, index=True)

