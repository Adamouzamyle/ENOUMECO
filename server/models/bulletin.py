from sqlalchemy import (
    Column,
    Integer,
    String,
    Date,
    DateTime,
    ForeignKey,
    UniqueConstraint,
    CheckConstraint,
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from core.database import Base


# ==============================================================
# COMPÉTENCES DU BULLETIN MATERNELLE
# ==============================================================
#
# Cette liste reprend les compétences imprimées sur le modèle
# de bulletin fourni.
#
# Les inscriptions manuscrites du document original ne sont
# volontairement pas prises en compte.
#
# ==============================================================

MATERNELLE_COMPETENCES = [

    # ----------------------------------------------------------
    # SOCIALISATION / VIE DE GROUPE
    # ----------------------------------------------------------

    "Écoute le groupe",

    "S'intègre à la classe",

    "Crée seul une activité ou un jeu",

    "Prend soin de son matériel",

    "Prend des risques mesurés en récréation",

    "Communique avec le groupe",

    "Accepte son partenaire",

    "Participe activement aux différentes activités",

    # ----------------------------------------------------------
    # LANGAGE
    # ----------------------------------------------------------

    "Acquiert un vocabulaire en français",

    "Répète des phrases en français et en arabe",

    "Est capable de saluer, de dire son nom",

    # ----------------------------------------------------------
    # REPÈRES / AUTONOMIE
    # ----------------------------------------------------------

    "Comprend les symboles",

    "Reconnaît quelques prénoms d'enfants d'amis",

    "Retrouve facilement sa place",

    "Sait se diriger vers les toilettes",

    # ----------------------------------------------------------
    # MOTRICITÉ / ACTIVITÉS
    # ----------------------------------------------------------

    "Se montre sensible aux couleurs / aux formes",

    "S'intéresse aux manipulations des outils et des objets",

    # ----------------------------------------------------------
    # ÉVEIL / EXPRESSION / LANGUE ARABE
    # ----------------------------------------------------------

    "Sait réciter la prière",

    "Sait réciter de courtes expressions ou textes",

    "Range à l'ordre",

    "Sait dire des invocations à quelques actes",
]


# ==============================================================
# BULLETIN
# ==============================================================

class Bulletin(Base):

    __tablename__ = "bulletins"

    # ----------------------------------------------------------
    # IDENTIFICATION
    # ----------------------------------------------------------

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    student_id = Column(
        Integer,
        ForeignKey(
            "students.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    classe_id = Column(
        Integer,
        ForeignKey(
            "classes.id",
            ondelete="SET NULL"
        ),
        nullable=True,
        index=True
    )

    school_year_id = Column(
        Integer,
        ForeignKey(
            "school_years.id",
            ondelete="SET NULL"
        ),
        nullable=True,
        index=True
    )

    # ----------------------------------------------------------
    # TYPE DE BULLETIN
    # ----------------------------------------------------------

    type_bulletin = Column(
        String(30),
        nullable=False,
        default="maternelle"
    )

    # ----------------------------------------------------------
    # NOM DE L'ANIMATRICE / ENSEIGNANTE
    # ----------------------------------------------------------

    nom_animatrice = Column(
        String(150),
        nullable=True
    )

    # ----------------------------------------------------------
    # OBSERVATION GÉNÉRALE
    # ----------------------------------------------------------

    observations_generales = Column(
        String(2000),
        nullable=True
    )

    # ----------------------------------------------------------
    # DATES
    # ----------------------------------------------------------

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now()
    )

    # ----------------------------------------------------------
    # RELATIONS
    # ----------------------------------------------------------

#     student = relationship(
#         "Student",
#         backref="bulletins"
#     )

#     classe = relationship(
#         "Classroom",
#         backref="bulletins"
#     )

#     school_year = relationship(
#         "SchoolYear",
#         backref="bulletins"
#     )

#     evaluations = relationship(
#         "BulletinEvaluation",
#         back_populates="bulletin",
#         cascade="all, delete-orphan",
#         order_by="BulletinEvaluation.bimestre, BulletinEvaluation.ordre"
#     )

#     periods = relationship(
#         "BulletinPeriod",
#         back_populates="bulletin",
#         cascade="all, delete-orphan",
#         order_by="BulletinPeriod.bimestre"
#     )

#     final_assessment = relationship(
#         "BulletinFinalAssessment",
#         back_populates="bulletin",
#         cascade="all, delete-orphan",
#         uselist=False
#     )

    # ----------------------------------------------------------
    # CONTRAINTE
    # ----------------------------------------------------------

    __table_args__ = (
        UniqueConstraint(
            "student_id",
            "school_year_id",
            "type_bulletin",
            name="uq_bulletin_student_year_type"
        ),
    )

    def __repr__(self):

        return (
            f"<Bulletin "
            f"{self.id} - "
            f"student={self.student_id} - "
            f"type={self.type_bulletin}>"
        )


# ==============================================================
# ÉVALUATION D'UNE COMPÉTENCE
# ==============================================================

class BulletinEvaluation(Base):

    __tablename__ = "bulletin_evaluations"

    # ----------------------------------------------------------
    # IDENTIFICATION
    # ----------------------------------------------------------

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    bulletin_id = Column(
        Integer,
        ForeignKey(
            "bulletins.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    # ----------------------------------------------------------
    # COMPÉTENCE
    # ----------------------------------------------------------

    competence = Column(
        String(255),
        nullable=False
    )

    # ----------------------------------------------------------
    # ORDRE D'AFFICHAGE
    # ----------------------------------------------------------

    ordre = Column(
        Integer,
        nullable=False,
        default=0
    )

    # ----------------------------------------------------------
    # BIMESTRE
    # ----------------------------------------------------------
    #
    # 1 = 1er bimestre
    # 2 = 2e bimestre
    # 3 = 3e bimestre
    # 4 = 4e bimestre
    # 5 = 5e bimestre
    #
    # ----------------------------------------------------------

    bimestre = Column(
        Integer,
        nullable=False
    )

    # ----------------------------------------------------------
    # NOTE
    # ----------------------------------------------------------
    #
    # Valeurs autorisées :
    #
    # A = Acquis
    # B = En cours d'acquisition
    # C = Non acquis
    # E = Excellent
    #
    # ----------------------------------------------------------

    note = Column(
        String(1),
        nullable=True
    )

    # ----------------------------------------------------------
    # DATE DE SAISIE
    # ----------------------------------------------------------

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now()
    )

    updated_at = Column(
        DateTime(timezone=True),
        onupdate=func.now()
    )

    # ----------------------------------------------------------
    # RELATION
    # ----------------------------------------------------------

#     bulletin = relationship(
#         "Bulletin",
#         back_populates="evaluations"
#     )

    # ----------------------------------------------------------
    # CONTRAINTES
    # ----------------------------------------------------------

    __table_args__ = (

        CheckConstraint(
            "bimestre >= 1 AND bimestre <= 5",
            name="ck_bulletin_evaluation_bimestre"
        ),

        CheckConstraint(
            "note IS NULL OR note IN ('A', 'B', 'C', 'E')",
            name="ck_bulletin_evaluation_note"
        ),

        UniqueConstraint(
            "bulletin_id",
            "competence",
            "bimestre",
            name="uq_bulletin_competence_bimestre"
        ),
    )

    def __repr__(self):

        return (
            f"<BulletinEvaluation "
            f"bulletin={self.bulletin_id} "
            f"bimestre={self.bimestre} "
            f"note={self.note}>"
        )


# ==============================================================
# SUIVI D'UN BIMESTRE
# ==============================================================

class BulletinPeriod(Base):

    __tablename__ = "bulletin_periods"

    # ----------------------------------------------------------
    # IDENTIFICATION
    # ----------------------------------------------------------

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    bulletin_id = Column(
        Integer,
        ForeignKey(
            "bulletins.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        index=True
    )

    # ----------------------------------------------------------
    # BIMESTRE
    # ----------------------------------------------------------

    bimestre = Column(
        Integer,
        nullable=False
    )

    # ----------------------------------------------------------
    # PRÉSENCES
    # ----------------------------------------------------------

    presence_effective = Column(
        Integer,
        nullable=True,
        default=0
    )

    absences = Column(
        Integer,
        nullable=True,
        default=0
    )

    presence_possible = Column(
        Integer,
        nullable=True,
        default=0
    )

    # ----------------------------------------------------------
    # APPRÉCIATION DU RESPONSABLE DE LA CLASSE
    # ----------------------------------------------------------

    appreciation_responsable = Column(
        String(1000),
        nullable=True
    )

    # ----------------------------------------------------------
    # VISA DU DIRECTEUR
    # ----------------------------------------------------------

    visa_directeur = Column(
        String(255),
        nullable=True
    )

    date_visa_directeur = Column(
        Date,
        nullable=True
    )

    # ----------------------------------------------------------
    # SIGNATURE DES PARENTS
    # ----------------------------------------------------------

    signature_parents = Column(
        String(255),
        nullable=True
    )

    date_signature_parents = Column(
        Date,
        nullable=True
    )

    # ----------------------------------------------------------
    # RELATION
    # ----------------------------------------------------------

#     bulletin = relationship(
#         "Bulletin",
#         back_populates="periods"
#     )

    # ----------------------------------------------------------
    # CONTRAINTES
    # ----------------------------------------------------------

    __table_args__ = (

        CheckConstraint(
            "bimestre >= 1 AND bimestre <= 5",
            name="ck_bulletin_period_bimestre"
        ),

        UniqueConstraint(
            "bulletin_id",
            "bimestre",
            name="uq_bulletin_period_bimestre"
        ),
    )

    def __repr__(self):

        return (
            f"<BulletinPeriod "
            f"bulletin={self.bulletin_id} "
            f"bimestre={self.bimestre}>"
        )


# ==============================================================
# BILAN DE FIN D'ANNÉE
# ==============================================================

class BulletinFinalAssessment(Base):

    __tablename__ = "bulletin_final_assessments"

    # ----------------------------------------------------------
    # IDENTIFICATION
    # ----------------------------------------------------------

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    bulletin_id = Column(
        Integer,
        ForeignKey(
            "bulletins.id",
            ondelete="CASCADE"
        ),
        nullable=False,
        unique=True,
        index=True
    )

    # ----------------------------------------------------------
    # BILAN DE FIN D'ANNÉE
    # ----------------------------------------------------------

    socialisation = Column(
        String(1),
        nullable=True
    )

    attitudes_scolaires = Column(
        String(1),
        nullable=True
    )

    langage = Column(
        String(1),
        nullable=True
    )

    decouverte_du_milieu = Column(
        String(1),
        nullable=True
    )

    imagination_creativite = Column(
        String(1),
        nullable=True
    )

    tari_hyat_langue_arabe = Column(
        String(1),
        nullable=True
    )

    # ----------------------------------------------------------
    # APPRÉCIATION GÉNÉRALE
    # ----------------------------------------------------------

    appreciation_generale = Column(
        String(2000),
        nullable=True
    )

    # ----------------------------------------------------------
    # RELATION
    # ----------------------------------------------------------

#     bulletin = relationship(
#         "Bulletin",
#         back_populates="final_assessment"
#     )

    # ----------------------------------------------------------
    # CONTRAINTES
    # ----------------------------------------------------------

    __table_args__ = (

        CheckConstraint(
            "socialisation IS NULL OR socialisation IN ('A', 'B', 'C', 'E')",
            name="ck_final_socialisation"
        ),

        CheckConstraint(
            "attitudes_scolaires IS NULL OR attitudes_scolaires IN ('A', 'B', 'C', 'E')",
            name="ck_final_attitudes_scolaires"
        ),

        CheckConstraint(
            "langage IS NULL OR langage IN ('A', 'B', 'C', 'E')",
            name="ck_final_langage"
        ),

        CheckConstraint(
            "decouverte_du_milieu IS NULL OR decouverte_du_milieu IN ('A', 'B', 'C', 'E')",
            name="ck_final_decouverte"
        ),

        CheckConstraint(
            "imagination_creativite IS NULL OR imagination_creativite IN ('A', 'B', 'C', 'E')",
            name="ck_final_imagination"
        ),

        CheckConstraint(
            "tari_hyat_langue_arabe IS NULL OR tari_hyat_langue_arabe IN ('A', 'B', 'C', 'E')",
            name="ck_final_arabe"
        ),
    )

    def __repr__(self):

        return (
            f"<BulletinFinalAssessment "
            f"bulletin={self.bulletin_id}>"
        )

