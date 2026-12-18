from sqlalchemy import create_engine, text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    """Configuration de l'application"""
    database_url: str = "sqlite:///./enoumeco.db"
    secret_key: str = "7f8a9b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6e7f8a9b0c1d2e3f4a5b6c7d8e9f0a"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    app_name: str = "ENOUMECO"
    app_version: str = "1.0.0"
    devise: str = "KMF"
    etablissement_nom: str = "ENOUMECO"
    etablissement_ville: str = "Moroni"
    etablissement_pays: str = "Comores"

    class Config:
        env_file = ".env"


# Instance des paramÃ¨tres
settings = Settings()

# Moteur de base de donnÃ©es
engine = create_engine(
    settings.database_url,
    connect_args={"check_same_thread": False},
    echo=False
)

# Session de base de donnÃ©es
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base dÃ©clarative
Base = declarative_base()


def get_db():
    """DÃ©pendance pour obtenir une session de base de donnÃ©es"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
