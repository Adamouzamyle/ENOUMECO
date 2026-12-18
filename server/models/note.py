# models/note.py
from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime


from core.database import Base



class Note(Base):
    __tablename__ = "notes"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, nullable=False)
    school_year_id = Column(Integer, nullable=True, index=True)
    matiere = Column(String, nullable=False)
    note_sur_20 = Column(String, nullable=True)
    coefficient = Column(String, nullable=True)
    niveau_developpement = Column(String, nullable=True)
    bimestre = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
