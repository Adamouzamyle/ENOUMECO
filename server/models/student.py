import re
from sqlalchemy import (
    Float,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func


from core.database import Base



class Student(Base):
    """Ã‰lÃ¨ve inscrit dans l'Ã©tablissement."""


    __tablename__ = "students"


    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )


    matricule = Column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
    )

    # CODE ELEVE 7 CHIFFRES
    code = Column(
        String(7),
        unique=True,
        nullable=True,
        index=True,
    )

    code_actif_id = Column(
        Integer,
        nullable=True,
    )

    inscriptions = relationship(
        "Inscription",
        back_populates="student",
    )

    @property
    def classes_historique(self):
        """Toutes les classes de l'Ã©lÃ¨ve (historique)."""
        noms = []
        for i in self.inscriptions:
            if i.classe and i.classe.nom not in noms:
                noms.append(i.classe.nom)
        return noms

    @property
    def annees_historique(self):
        """Toutes les annÃ©es de l'Ã©lÃ¨ve, format AA/AA."""
        annees = []

        def format_court(libelle):
            chiffres = re.findall(r"\d{4}", str(libelle))
            if len(chiffres) >= 2:
                return (
                    chiffres[0][2:] + "/" + chiffres[1][2:]
                )
            return str(libelle)

        for i in self.inscriptions:
            if i.school_year:
                affichage = format_court(
                    i.school_year.libelle
                )
                if affichage not in annees:
                    annees.append(affichage)
        return annees

    @property
    def code_actif(self):
        """Code actif sÃ©lectionnÃ© (dict ou None)."""
        if not self.code_actif_id:
            return None

        def format_court(libelle):
            chiffres = re.findall(
                r"\d{4}", str(libelle)
            )
            if len(chiffres) >= 2:
                return (
                    chiffres[0][2:] + "/"
                    + chiffres[1][2:]
                )
            return str(libelle)

        for i in self.inscriptions:
            if i.id == self.code_actif_id:
                return {
                    "id": i.id,
                    "code": i.code,
                    "classe": (
                        i.classe.nom
                        if i.classe else ""
                    ),
                    "annee": (
                        format_court(
                            i.school_year.libelle
                        )
                        if i.school_year else ""
                    ),
                }

        return None

    @property
    def historique(self):
        """Historique alignÃ© : code | annÃ©e | classe."""
        resultats = []

        def format_court(libelle):
            chiffres = re.findall(r"\d{4}", str(libelle))
            if len(chiffres) >= 2:
                return (
                    chiffres[0][2:] + "/" + chiffres[1][2:]
                )
            return str(libelle)

        for i in self.inscriptions:
            resultats.append({
                "id": i.id,
                "code": i.code,
                "annee": (
                    format_court(i.school_year.libelle)
                    if i.school_year else ""
                ),
                "classe": (
                    i.classe.nom if i.classe else ""
                ),
            })
        return resultats

    @property
    def codes_historique(self):
        """Tous les codes de l'Ã©lÃ¨ve (anciens + actuel)."""
        codes = [
            i.code for i in self.inscriptions if i.code
        ]
        if self.code and self.code not in codes:
            codes.append(self.code)
        return codes


    nom = Column(
        String(50),
        nullable=False,
        index=True,
    )


    prenom = Column(
        String(50),
        nullable=False,
        index=True,
    )


    mode_paiement = Column(
        String(20),
        nullable=True,
        server_default='Normal',
    )

    arret_cours = Column(
        Boolean,
        nullable=True,
        default=False,
    )


    remise = Column(
        Integer,
        nullable=True,
        default=0,
    )

    remise_50 = Column(
        Boolean,
        nullable=False,
        default=False,
        server_default="0",
    )

    ecolage_final = Column(
        Float,
        nullable=False,
        default=0.0,
        server_default="0",
    )

    remise_verrouillee = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="1",
    )


    date_naissance = Column(
        Date,
        nullable=True,
    )


    lieu_naissance = Column(
        String(100),
        nullable=True,
    )


    sexe = Column(
        String(10),
        nullable=True,
    )


    adresse = Column(
        String(200),
        nullable=True,
    )


    parent_full_name = Column(
        String(150),
        nullable=True,
    )


    telephone_parent_a = Column(
        String(20),
        nullable=True,
    )


    telephone_parent_b = Column(
        String(20),
        nullable=True,
    )


    whatsapp_parent = Column(
        String(20),
        nullable=True,
    )


    etablissement_origine = Column(
        String(100),
        nullable=True,
    )


    classe_id = Column(
        Integer,
        ForeignKey(
            "classes.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )


    school_year_id = Column(
        Integer,
        ForeignKey(
            "school_years.id",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )


    photo = Column(
        String(255),
        nullable=True,
    )


    coranique_inclus = Column(
        Boolean,
        default=False,
        nullable=False,
        server_default="0",
    )

    garderie = Column(
        Integer,
        nullable=True,
        default=0,
    )

    garderie_inclus = Column(
        Boolean,
        default=False,
        nullable=False,
        server_default="0",
    )

    is_active = Column(
        Boolean,
        default=True,
        nullable=False,
    )


    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


    # Relations
    classe = relationship("Classroom")
    school_year = relationship("SchoolYear")
    evaluations = relationship("StudentEvaluation")


    def __repr__(self) -> str:
        return (
            f"<Student "
            f"id={self.id} "
            f"matricule={self.matricule!r} "
            f"nom={self.nom!r} "
            f"prenom={self.prenom!r}>"
        )

class Inscription(Base):
    """Historique d'inscription d'un Ã©lÃ¨ve
    (une ligne par couple annÃ©e scolaire / classe)."""

    __tablename__ = "inscriptions"

    id = Column(
        Integer,
        primary_key=True,
        index=True,
    )

    student_id = Column(
        Integer,
        ForeignKey("students.id"),
        nullable=False,
        index=True,
    )

    code = Column(
        String(7),
        unique=True,
        nullable=False,
        index=True,
    )

    classe_id = Column(
        Integer,
        ForeignKey("classes.id"),
        nullable=True,
    )

    school_year_id = Column(
        Integer,
        ForeignKey("school_years.id"),
        nullable=True,
    )

    created_at = Column(
        DateTime,
        server_default=func.now(),
    )

    student = relationship(
        "Student",
        back_populates="inscriptions",
    )

    classe = relationship("Classroom")
    school_year = relationship("SchoolYear")
