# -*- coding: utf-8 -*-

import os
import shutil
import uuid

from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta, timezone
import random
from pathlib import Path
from typing import Optional
from models.note import Note
from models.payment import Payment
from models.boutique import (
    BoutiqueStock,
    BoutiqueVente,
    BoutiqueRecette,
)

from fastapi import (
    Body,
    Depends,
    FastAPI,
    File,
    Form,
    HTTPException,
    Query,
    Response,
    UploadFile,
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import (
    OAuth2PasswordBearer,
    OAuth2PasswordRequestForm,
)
from fastapi.staticfiles import StaticFiles

from jose import JWTError, jwt
from passlib.context import CryptContext

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload
from sqlalchemy import (
    or_,
    Column,
    ForeignKey,
    Integer,
    String,
    Boolean,
    Float,
    DateTime,
)
from sqlalchemy import Float
from sqlalchemy import func

from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()
from models.user import User
from models.horaires import HorairesTravail

class Classroom(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, index=True)
    nom = Column(String, nullable=False)

    students = relationship(
        "Student",
        back_populates="classe",
        cascade="all, delete-orphan",
    )

    classe = relationship(
        "Classroom",
        back_populates="students",
    )

from core.database import (
    Base,
    engine,
    get_db,
    settings,
)

from models.student import Student, Inscription
from models.classroom import Classroom
from models.school_year import SchoolYear
from models.student_evaluation import StudentEvaluation
from models.subject import Subject, ClassSubject
from models.evaluation import (
    ClassEvaluationRule,
)
from models.settings import (
    ClassCategory,
    SubjectCategory,
)
from models.teacher import Teacher, TeacherClass
from models.employee import Employee
from models.transport import (
    Bus,
    CarburantBus,
    MecaniqueBus,
    TransportAbonnement,
    TransportPaiement,
)
from schemas.teacher import (
    TeacherCreate,
    TeacherUpdate,
    TeacherResponse,
)
from schemas.employee import (
    EmployeeCreate,
    EmployeeResponse,
    EmployeeUpdate,
)
from schemas.transport import (
    BusCreate,
    CarburantBusCreate,
    MecaniqueBusCreate,
    BusUpdate,
    TransportAbonnementCreate,
    TransportAbonnementUpdate,
    TransportPaiementCreate,
)
from schemas.student import StudentResponse
from schemas.classroom import (
    ClassroomCreate,
    ClassroomUpdate,
    ClassroomResponse,
)

from schemas.school_year import (
    SchoolYearCreate,
    SchoolYearUpdate,
    SchoolYearResponse,
)
from schemas.settings import (
    ClassCategoryCreate,
    ClassCategoryResponse,
    SubjectCategoryCreate,
    SubjectCategoryResponse,
)
from schemas.subject import (
    SubjectCreate,
    SubjectUpdate,
    SubjectResponse,
    SubjectSettingsResponse,
    ClassSubjectCreate,
    ClassSubjectUpdate,
    ClassSubjectResponse,
)
from schemas.evaluation import (
    ClassEvaluationRuleCreate,
    ClassEvaluationRuleUpdate,
    ClassEvaluationRuleResponse,
    ClassEvaluationConfigResponse,
)
from schemas.student_evaluation import (
    StudentEvaluationCreate,
    StudentEvaluationUpdate,
    StudentEvaluationResponse,
    BulletinResponse,
)

# ============================================================
# CONFIGURATION
# ============================================================

import sys
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent
UPLOAD_ROOT = BASE_DIR / "uploads"
UPLOAD_DIR = UPLOAD_ROOT / "students"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto",
)

oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login",
)

ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:3000,"
        "http://localhost:5173,"
        "http://127.0.0.1:3000,"
        "http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]

# ============================================================
# OUTILS
# ============================================================

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def normalize_text(value: Optional[str]) -> Optional[str]:
    if value is None:
        return None

    value = value.strip()
    return value if value else None

def parse_optional_int(value) -> Optional[int]:
    if value is None:
        return None

    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None

    try:
        parsed = int(value)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Valeur numÃ©rique invalide.",
        ) from exc

    if parsed <= 0:
        raise HTTPException(
            status_code=400,
            detail="L'identifiant doit Ãªtre supÃ©rieur Ã  zÃ©ro.",
        )

    return parsed

def parse_optional_date(value) -> Optional[date]:
    if value is None:
        return None

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        value = value.strip()
        if not value:
            return None

    try:
        return date.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=400,
            detail="Date invalide. Utilisez le format YYYY-MM-DD.",
        ) from exc

def save_student_photo(photo: UploadFile) -> str:
    extension = Path(photo.filename or "").suffix.lower()
    allowed_extensions = {".jpg", ".jpeg", ".png", ".webp"}

    if extension not in allowed_extensions:
        raise HTTPException(
            status_code=400,
            detail=(
                "Format de photo non autorisÃ©. "
                "Utilisez JPG, JPEG, PNG ou WEBP."
            ),
        )

    filename = f"{uuid.uuid4().hex}{extension}"
    destination = UPLOAD_DIR / filename

    try:
        with destination.open("wb") as buffer:
            shutil.copyfileobj(photo.file, buffer)
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail="Impossible d'enregistrer la photo.",
        ) from exc

    return f"uploads/students/{filename}"

def delete_student_photo(photo_path: Optional[str]) -> None:
    if not photo_path:
        return

    relative_path = Path(photo_path)

    if relative_path.is_absolute():
        return

    try:
        target = (BASE_DIR / relative_path).resolve()
        upload_root = UPLOAD_ROOT.resolve()

        if upload_root not in target.parents:
            return

        if target.exists() and target.is_file():
            target.unlink()
    except OSError:
        pass

def generate_student_matricule(db: Session) -> str:
    students = (
        db.query(Student.matricule)
        .filter(Student.matricule.like("ENO%"))
        .all()
    )

    numbers = []

    for (matricule,) in students:
        if not matricule:
            continue

        suffix = matricule[3:]

        if suffix.isdigit():
            numbers.append(int(suffix))

    next_number = max(numbers, default=0) + 1
    return f"ENO{next_number:05d}"

def student_response_data(student: Student) -> dict:
    return {
        "id": student.id,
        "matricule": student.matricule,
        "nom": student.nom,
        "prenom": student.prenom,
        "date_naissance": student.date_naissance,
        "lieu_naissance": student.lieu_naissance,
        "sexe": student.sexe,
        "adresse": student.adresse,
        "telephone_parent_a": student.telephone_parent_a,
        "telephone_parent_b": student.telephone_parent_b,
        "whatsapp_parent": student.whatsapp_parent,
        "etablissement_origine": student.etablissement_origine,
        "classe_id": student.classe_id,
        "school_year_id": student.school_year_id,
        "photo": student.photo,
        "is_active": student.is_active,
        "created_at": student.created_at,
        "updated_at": student.updated_at,
        "remise_50": student.remise_50,
        "remise_verrouillee": student.remise_verrouillee,
        "ecolage_final": student.ecolage_final,
        "classe": student.classe,
        "school_year": student.school_year,
    }

def evaluation_response_data(
    evaluation: StudentEvaluation,
) -> dict:
    return {
        "id": evaluation.id,
        "student_id": evaluation.student_id,
        "classe_id": evaluation.classe_id,
        "subject_id": evaluation.subject_id,
        "school_year_id": evaluation.school_year_id,
        "bimestre": evaluation.bimestre,
        "value": evaluation.value,
        "code": evaluation.code,
        "appreciation": evaluation.appreciation,
        "rule_id": evaluation.rule_id,
        "commentaire": evaluation.commentaire,
        "is_active": evaluation.is_active,
        "created_at": evaluation.created_at,
        "updated_at": evaluation.updated_at,
        "student_nom": (
            evaluation.student.nom
            if evaluation.student
            else None
        ),
        "student_prenom": (
            evaluation.student.prenom
            if evaluation.student
            else None
        ),
        "student_matricule": (
            evaluation.student.matricule
            if evaluation.student
            else None
        ),
        "classe_nom": (
            evaluation.classe.nom
            if evaluation.classe
            else None
        ),
        "subject_nom": (
            evaluation.subject.nom
            if evaluation.subject
            else None
        ),
    }

def get_class_rule(
    db: Session,
    classe_id: int,
    value: Optional[float],
    code: Optional[str],
) -> Optional[ClassEvaluationRule]:
    query = (
        db.query(ClassEvaluationRule)
        .filter(
            ClassEvaluationRule.classe_id == classe_id,
            ClassEvaluationRule.is_active.is_(True),
        )
    )

    if value is not None:
        return (
            query
            .filter(
                ClassEvaluationRule.note_min <= value,
                ClassEvaluationRule.note_max >= value,
            )
            .order_by(ClassEvaluationRule.ordre.asc())
            .first()
        )

    if code:
        return (
            query
            .filter(
                ClassEvaluationRule.code == code.upper(),
            )
            .order_by(ClassEvaluationRule.ordre.asc())
            .first()
        )

    return None

def validate_class_subject(
    db: Session,
    classe_id: int,
    subject_id: int,
) -> tuple[Classroom, Subject, ClassSubject]:
    classe = (
        db.query(Classroom)
        .filter(
            Classroom.id == classe_id,
            Classroom.is_active.is_(True),
        )
        .first()
    )

    if not classe:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable ou inactive.",
        )

    subject = (
        db.query(Subject)
        .filter(
            Subject.id == subject_id,
            Subject.is_active.is_(True),
        )
        .first()
    )

    if not subject:
        raise HTTPException(
            status_code=404,
            detail="MatiÃ¨re introuvable ou inactive.",
        )

    association = (
        db.query(ClassSubject)
        .filter(
            ClassSubject.classe_id == classe_id,
            ClassSubject.subject_id == subject_id,
            ClassSubject.is_active.is_(True),
        )
        .first()
    )

    if not association:
        raise HTTPException(
            status_code=400,
            detail=(
                "Cette matiÃ¨re n'est pas associÃ©e "
                "Ã  la classe sÃ©lectionnÃ©e."
            ),
        )

    return classe, subject, association

# ============================================================
# AUTHENTIFICATION
# ============================================================

def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    return pwd_context.verify(
        plain_password,
        hashed_password,
    )

def get_password_hash(password: str) -> str:
    return pwd_context.hash(password)

def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    to_encode = data.copy()

    expire = utc_now() + (
        expires_delta
        or timedelta(
            minutes=settings.access_token_expire_minutes
        )
    )

    to_encode["exp"] = expire

    return jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm,
    )

def authenticate_user(
    db: Session,
    username: str,
    password: str,
) -> Optional[User]:
    user = (
        db.query(User)
        .filter(User.username == username)
        .first()
    )

    if not user:
        return None

    if not verify_password(
        password,
        user.password_hash,
    ):
        return None

    return user

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    credentials_exception = HTTPException(
        status_code=401,
        detail="Identifiants invalides ou session expirÃ©e.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm],
        )

        username = payload.get("sub")

        if not username:
            raise credentials_exception

    except JWTError as exc:
        raise credentials_exception from exc

    user = (
        db.query(User)
        .filter(User.username == username)
        .first()
    )

    if user is None:
        raise credentials_exception

    if not user.is_active:
        raise HTTPException(
            status_code=403,
            detail="Utilisateur dÃ©sactivÃ©.",
        )

    return user

# ============================================================
# INITIALISATION
# ============================================================

app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_ROOT)),
    name="uploads",
)

# ============================================================
# ROUTES SYSTÃˆME
# ============================================================

@app.get("/")
def root():
    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "status": "online",
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}

# ============================================================
# AUTHENTIFICATION
# ============================================================
from fastapi import Request as _Request


# ==============================
# PRODUITS ENOUMECO
# ==============================
from models.produit import ProduitEnoumeco
from models.retention import (
    RetentionPonctualite,
    EvaluationPonctualite,
    ZktecoPointage,
)
from pydantic import BaseModel

class ProduitEnoumecoCreate(BaseModel):
    nom: str
    reference: str = ""
    prix_achat: float = 0
    quantite: int = 0
    montant_total: float = 0
    type_produit: str = ""
    date_expiration: Optional[date] = None
    date_enregistrement: Optional[date] = None

@app.get("/api/produits-enoumeco")
def lister_produits_enoumeco(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    produits = db.query(ProduitEnoumeco).order_by(ProduitEnoumeco.id).all()
    resultat = []
    for p in produits:
        resultat.append({
            "id": p.id,
            "nom": p.nom,
            "reference": p.reference or "",
            "prix_achat": p.prix_achat or 0,
            "quantite": p.quantite or 0,
            "montant_total": p.montant_total or 0,
            "type_produit": p.type_produit or "",
            "date_expiration": p.date_expiration.strftime("%Y-%m-%d") if p.date_expiration else "",
            "date_enregistrement": p.date_enregistrement.strftime("%Y-%m-%d") if p.date_enregistrement else "",
        })
    return resultat

@app.post("/api/produits-enoumeco")
def creer_produit_enoumeco(donnees: ProduitEnoumecoCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    produit = ProduitEnoumeco(
        nom=donnees.nom,
        reference=donnees.reference or None,
        prix_achat=donnees.prix_achat,
        quantite=donnees.quantite,
        montant_total=donnees.montant_total,
        type_produit=donnees.type_produit,
        date_expiration=donnees.date_expiration,
        date_enregistrement=donnees.date_enregistrement,
    )
    db.add(produit)
    db.commit()
    db.refresh(produit)
    return {
        "id": produit.id,
        "message": "Produit enregistre."
    }


class HorairesTravailCreate(BaseModel):
    jour: str
    heure_entree: str = ""
    heure_sortie: str = ""
    periode: str = "matin"


class HorairesTravailBulk(BaseModel):
    horaires: list[HorairesTravailCreate]


def _assurer_colonne_periode(db):
    from sqlalchemy import text
    try:
        db.execute(
            text(
                "ALTER TABLE"
                " horaires_travail"
                " ADD COLUMN periode"
                " VARCHAR"
            )
        )
        db.commit()
    except Exception:
        db.rollback()


@app.get("/api/horaires-travail")
def lister_horaires_travail(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    _assurer_colonne_periode(db)
    horaires = (
        db.query(HorairesTravail)
        .order_by(HorairesTravail.id)
        .all()
    )
    resultat = []
    for h in horaires:
        resultat.append(
            {
                "id": h.id,
                "jour": h.jour,
                "heure_entree": (
                    h.heure_entree or ""
                ),
                "heure_sortie": (
                    h.heure_sortie or ""
                ),
                "periode": (
                    h.periode or "matin"
                ),
            }
        )
    return resultat


@app.post("/api/horaires-travail")
def enregistrer_horaires_travail(
    donnees: HorairesTravailBulk,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    _assurer_colonne_periode(db)
    db.query(HorairesTravail).delete()
    for h in donnees.horaires:
        db.add(
            HorairesTravail(
                jour=h.jour,
                heure_entree=(
                    h.heure_entree or None
                ),
                heure_sortie=(
                    h.heure_sortie or None
                ),
                periode=(
                    h.periode or "matin"
                ),
            )
        )
    db.commit()
    return {
        "message": (
            "Horaires enregistres."
        )
    }


from sqlalchemy import text as _text_migration
try:
    with engine.begin() as _conn:
        _conn.execute(
            _text_migration(
                "ALTER TABLE"
                " evaluations_ponctualites"
                " ADD COLUMN"
                " cumulation_totale FLOAT"
            )
        )
except Exception:
    pass


# Migration remise 50%
try:
    with engine.begin() as _conn:
        _conn.execute(
            _text_migration(
                "ALTER TABLE students"
                " ADD COLUMN remise_50"
                " BOOLEAN DEFAULT 0"
            )
        )
except Exception:
    pass

try:
    from sqlalchemy import text
    from core.database import engine
    with engine.connect() as conn:
        conn.execute(text(
            "ALTER TABLE students ADD COLUMN "
            "ecolage_final FLOAT DEFAULT 0"
        ))
        conn.commit()
        print("Colonne ecolage_final ajoutee a students.")
except Exception:
    pass

try:
    with engine.begin() as _conn:
        _conn.execute(
            _text_migration(
                "ALTER TABLE students"
                " ADD COLUMN remise_verrouillee"
                " BOOLEAN DEFAULT 1"
            )
        )
except Exception:
    pass


class RetentionPonctualiteCreate(BaseModel):
    matricule: str
    nom_prenom: str = ""
    fonction: str = ""
    nombre_heures: str = ""
    retenu_minute_heure: float = 0
    retenu_absence: float = 0
    salaire_base: float = 0
    date: Optional[date] = None
    journee: str = "Une seule"


@app.get("/api/retentions-ponctualites")
def lister_retentions_ponctualites(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    retenues = (
        db.query(RetentionPonctualite)
        .order_by(
            RetentionPonctualite.id
        )
        .all()
    )
    resultat = []
    for r in retenues:
        resultat.append(
            {
                "id": r.id,
                "matricule": r.matricule,
                "nom_prenom": (
                    r.nom_prenom or ""
                ),
                "fonction": (
                    r.fonction or ""
                ),
                "nombre_heures": (
                    r.nombre_heures or ""
                ),
                "retenu_minute_heure": (
                    r.retenu_minute_heure
                    or 0
                ),
                "retenu_absence": (
                    r.retenu_absence or 0
                ),
                "salaire_base": (
                    r.salaire_base or 0
                ),
                "journee": (
                    r.journee
                    or "Une seule"
                ),
                "date": (
                    r.date.strftime(
                        "%Y-%m-%d"
                    )
                    if r.date
                    else ""
                ),
            }
        )
    return resultat


@app.post("/api/retentions-ponctualites")
def creer_retention_ponctualite(
    donnees: RetentionPonctualiteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    retenue = RetentionPonctualite(
        matricule=donnees.matricule,
        nom_prenom=(
            donnees.nom_prenom or None
        ),
        fonction=(
            donnees.fonction or None
        ),
        nombre_heures=(
            donnees.nombre_heures or None
        ),
        retenu_minute_heure=(
            donnees.retenu_minute_heure
        ),
        retenu_absence=(
            donnees.retenu_absence
        ),
        salaire_base=(
            donnees.salaire_base
        ),
        date=(
            datetime.strptime(
                donnees.date,
                "%Y-%m-%d",
            ).date()
            if donnees.date
            else None
        ),
        journee=(
            donnees.journee
            or "Une seule"
        ),
    )
    db.add(retenue)
    db.commit()
    db.refresh(retenue)
    return {
        "id": retenue.id,
        "message": "Retenue enregistree.",
    }


@app.put(
    "/api/retentions-ponctualites/{retention_id}"
)
def modifier_retention_ponctualite(
    retention_id: int,
    donnees: RetentionPonctualiteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    retenue = (
        db.query(RetentionPonctualite)
        .filter(
            RetentionPonctualite.id
            == retention_id
        )
        .first()
    )
    if not retenue:
        from fastapi import (
            HTTPException,
        )

        raise HTTPException(
            status_code=404,
            detail="Retenue introuvable.",
        )
    retenue.matricule = (
        donnees.matricule
    )
    retenue.nom_prenom = (
        donnees.nom_prenom or None
    )
    retenue.fonction = (
        donnees.fonction or None
    )
    retenue.nombre_heures = (
        donnees.nombre_heures or None
    )
    retenue.retenu_minute_heure = (
        donnees.retenu_minute_heure
    )
    retenue.salaire_base = (
        donnees.salaire_base
    )
    retenue.journee = (
        donnees.journee
        or "Une seule"
    )
    retenue.date = donnees.date
    db.commit()
    db.refresh(retenue)
    return {
        "id": retenue.id,
        "message": "Retenue modifiee.",
    }


@app.delete(
    "/api/retentions-ponctualites/{retention_id}"
)
def supprimer_retention_ponctualite(
    retention_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    retenue = (
        db.query(RetentionPonctualite)
        .filter(
            RetentionPonctualite.id
            == retention_id
        )
        .first()
    )
    if not retenue:
        from fastapi import (
            HTTPException,
        )

        raise HTTPException(
            status_code=404,
            detail="Retenue introuvable.",
        )
    db.delete(retenue)
    db.commit()
    return {
        "message": "Retenue supprimee.",
    }


@app.put(
    "/api/retentions-ponctualites/"
    "{retention_id}"
)
def modifier_retention_ponctualite(
    retention_id: int,
    donnees: RetentionPonctualiteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    retenue = (
        db.query(RetentionPonctualite)
        .filter(
            RetentionPonctualite.id
            == retention_id
        )
        .first()
    )
    if not retenue:
        from fastapi import (
            HTTPException,
        )

        raise HTTPException(
            status_code=404,
            detail="Retenue introuvable.",
        )
    retenue.matricule = (
        donnees.matricule
    )
    retenue.nom_prenom = (
        donnees.nom_prenom or None
    )
    retenue.fonction = (
        donnees.fonction or None
    )
    retenue.nombre_heures = (
        donnees.nombre_heures or None
    )
    retenue.retenu_minute_heure = (
        donnees.retenu_minute_heure
    )
    retenue.retenu_absence = (
        donnees.retenu_absence
    )
    retenue.salaire_base = (
        donnees.salaire_base
    )
    retenue.journee = (
        donnees.journee
        or "Une seule"
    )
    retenue.date = donnees.date
    db.commit()
    db.refresh(retenue)
    return {
        "id": retenue.id,
        "message": "Retenue modifiee.",
    }


@app.post("/api/auth/login")
def login(
    request: _Request,
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    try:
        user = authenticate_user(db, form_data.username, form_data.password)
        db.add(HistoriqueConnexion(
            matricule=form_data.username,
            succes=user is not None,
            user_id=user.id if user else None,
            adresse_ip=request.client.host if request.client else None,
        ))
        db.commit()
        if not user:
            raise HTTPException(
                status_code=401,
                detail="Matricule ou mot de passe incorrect.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        user.last_login = datetime.utcnow()
        db.commit()
        access_token = create_access_token(data={"sub": user.username})
        return {"access_token": access_token, "token_type": "bearer"}
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la connexion.",
        )



@app.get("/api/users/me")
def read_current_user(
    current_user: User = Depends(get_current_user),
):
    return {
        "id": current_user.id,
        "username": current_user.username,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "email": current_user.email,
        "is_active": current_user.is_active,
    }

# ============================================================
# CLASSES
# ============================================================

@app.get(
    "/api/classes",
    response_model=list[ClassroomResponse],
)
def get_classes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Classroom)
        .filter(Classroom.is_active.is_(True))
        .order_by(Classroom.nom.asc())
        .all()
    )

@app.get(
    "/api/classes-settings",
    response_model=list[ClassroomResponse],
)
def get_classes_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Classroom)
        .order_by(Classroom.nom.asc())
        .all()
    )

@app.post(
    "/api/classes",
    response_model=ClassroomResponse,
    status_code=201,
)
def create_class(
    data: ClassroomCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    nom = data.nom.strip()

    if (
        db.query(Classroom)
        .filter(Classroom.nom == nom)
        .first()
    ):
        raise HTTPException(
            status_code=400,
            detail="Cette classe existe dÃ©jÃ .",
        )

    item = Classroom(
        nom=nom,
        category_id=data.category_id,
        ordre=data.ordre,
        is_active=data.is_active,
        niveau=data.niveau,
    )

    db.add(item)
    db.commit()
    db.refresh(item)

    return item

@app.put(
    "/api/classes/{class_id}",
    response_model=ClassroomResponse,
)
def update_class(
    class_id: int,
    data: ClassroomUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = (
        db.query(Classroom)
        .filter(Classroom.id == class_id)
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    updates = data.model_dump(exclude_unset=True)

    if "nom" in updates:
        nom = updates["nom"].strip()

        duplicate = (
            db.query(Classroom)
            .filter(
                Classroom.nom == nom,
                Classroom.id != class_id,
            )
            .first()
        )

        if duplicate:
            raise HTTPException(
                status_code=400,
                detail="Cette classe existe dÃ©jÃ .",
            )

        item.nom = nom

    db.commit()
    db.refresh(item)

    return item

@app.delete("/api/classes/{class_id}")
def delete_class(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = (
        db.query(Classroom)
        .filter(Classroom.id == class_id)
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    item.is_active = False
    db.commit()

    return {"message": "Classe dÃ©sactivÃ©e avec succÃ¨s."}

@app.post(
    "/api/classes-settings",
    response_model=ClassroomResponse,
    status_code=201,
)
def create_class_settings_alias(
    data: ClassroomCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_class(data, db, current_user)

# ============================================================
# CATÃ‰GORIES DE CLASSES
# ============================================================

@app.get(
    "/api/class-categories",
    response_model=list[ClassCategoryResponse],
)
def get_class_categories(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(ClassCategory)
        .filter(ClassCategory.is_active.is_(True))
        .order_by(ClassCategory.nom.asc())
        .all()
    )

@app.post(
    "/api/class-categories",
    response_model=ClassCategoryResponse,
    status_code=201,
)
def create_class_category(
    data: ClassCategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    nom = data.nom.strip()

    if (
        db.query(ClassCategory)
        .filter(ClassCategory.nom == nom)
        .first()
    ):
        raise HTTPException(
            status_code=400,
            detail="Cette catÃ©gorie de classe existe dÃ©jÃ .",
        )

    item = ClassCategory(
        nom=nom,
        is_active=data.is_active,
    )

    db.add(item)
    db.commit()
    db.refresh(item)

    return item

# ============================================================
# ANNÃ‰ES SCOLAIRES
# ============================================================

@app.get(
    "/api/school-years/all",
    response_model=list[SchoolYearResponse],
)
def get_all_school_years(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(SchoolYear)
        .order_by(
            SchoolYear.date_debut.desc(),
            SchoolYear.libelle.asc(),
        )
        .all()
    )

@app.get(
    "/api/school-years-settings",
    response_model=list[SchoolYearResponse],
)
def get_school_years_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(SchoolYear)
        .order_by(
            SchoolYear.date_debut.desc(),
            SchoolYear.libelle.asc(),
        )
        .all()
    )

@app.get(
    "/api/school-years-settings/{year_id}",
    response_model=SchoolYearResponse,
)
def get_school_year_settings(
    year_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = (
        db.query(SchoolYear)
        .filter(SchoolYear.id == year_id)
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="AnnÃ©e scolaire introuvable.",
        )

    return item

@app.post(
    "/api/school-years-settings",
    response_model=SchoolYearResponse,
    status_code=201,
)
def create_school_year(
    data: SchoolYearCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = (
        db.query(SchoolYear)
        .filter(SchoolYear.libelle == data.libelle)
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=400,
            detail="Cette annÃ©e scolaire existe dÃ©jÃ .",
        )

    item = SchoolYear(
        libelle=data.libelle,
        date_debut=data.date_debut,
        date_fin=data.date_fin,
        is_active=data.is_active,
    )

    db.add(item)
    db.commit()
    db.refresh(item)

    return item

@app.put(
    "/api/school-years-settings/{year_id}",
    response_model=SchoolYearResponse,
)
def update_school_year_settings(
    year_id: int,
    data: SchoolYearUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = (
        db.query(SchoolYear)
        .filter(SchoolYear.id == year_id)
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="AnnÃ©e scolaire introuvable.",
        )

    updates = data.model_dump(exclude_unset=True)

    if "libelle" in updates:
        duplicate = (
            db.query(SchoolYear)
            .filter(
                SchoolYear.libelle == updates["libelle"],
                SchoolYear.id != year_id,
            )
            .first()
        )

        if duplicate:
            raise HTTPException(
                status_code=400,
                detail="Ce libellÃ© existe dÃ©jÃ .",
            )

    for key, value in updates.items():
        setattr(item, key, value)

    if (
        item.date_debut is not None
        and item.date_fin is not None
        and item.date_debut > item.date_fin
    ):
        raise HTTPException(
            status_code=400,
            detail="La date de dÃ©but doit prÃ©cÃ©der la date de fin.",
        )

    db.commit()
    db.refresh(item)

    return item

@app.delete("/api/school-years-settings/{year_id}")
def delete_school_year_settings(
    year_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = (
        db.query(SchoolYear)
        .filter(SchoolYear.id == year_id)
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="AnnÃ©e scolaire introuvable.",
        )

    item.is_active = False
    db.commit()

    return {"message": "AnnÃ©e scolaire dÃ©sactivÃ©e avec succÃ¨s."}

# ============================================================
# MATIÃˆRES
# ============================================================

@app.get(
    "/api/subjects-settings",
    response_model=list[SubjectResponse],
)
def get_subjects_settings(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Subject)
        .order_by(
            Subject.ordre.asc(),
            Subject.nom.asc(),
        )
        .all()
    )

@app.get(
    "/api/subjects",
    response_model=list[SubjectResponse],
)
def get_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return (
        db.query(Subject)
        .filter(Subject.is_active.is_(True))
        .order_by(
            Subject.ordre.asc(),
            Subject.nom.asc(),
        )
        .all()
    )

@app.get(
    "/api/subjects/all",
    response_model=list[SubjectSettingsResponse],
)
def get_all_subjects(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    category_names = {
        1: "Maternelle",
        2: "Primaire",
        3: "CollÃ¨ge",
    }

    subjects = (
        db.query(Subject)
        .filter(Subject.is_active.is_(True))
        .order_by(
            Subject.ordre.asc(),
            Subject.nom.asc(),
        )
        .all()
    )

    result = []

    for subject in subjects:
        # Toutes les associations actives pour cette matiÃ¨re
        associations = (
            db.query(ClassSubject)
            .filter(
                ClassSubject.subject_id == subject.id,
                ClassSubject.is_active.is_(True),
            )
            .order_by(ClassSubject.id.asc())
            .all()
        )

        classes_data = []

        for assoc in associations:
            classe = (
                db.query(Classroom)
                .filter(Classroom.id == assoc.classe_id)
                .first()
            )

            classes_data.append(
                {
                    "class_subject_id": assoc.id,
                    "class_id": assoc.classe_id,
                    "class_nom": classe.nom if classe else None,
                    "coefficient": assoc.coefficient,
                    "ordre": assoc.ordre,
                }
            )

        # CompatibilitÃ© avec le client : on garde les anciens champs
        # en mettant la premiÃ¨re association (ou None)
        first = classes_data[0] if classes_data else None

        result.append(
            SubjectSettingsResponse(
                id=subject.id,
                nom=subject.nom,
                description=subject.description,
                ordre=subject.ordre,
                is_active=subject.is_active,

                category_id=subject.category_id,
                category_nom=category_names.get(
                    subject.category_id
                ),

                class_subject_id=(
                    first["class_subject_id"]
                    if first is not None
                    else None
                ),

                class_id=(
                    first["class_id"]
                    if first is not None
                    else None
                ),
                class_nom=(
                    first["class_nom"]
                    if first is not None
                    else None
                ),

                classe_id=(
                    first["class_id"]
                    if first is not None
                    else None
                ),
                classe_nom=(
                    first["class_nom"]
                    if first is not None
                    else None
                ),

                coefficient=(
                    first["coefficient"]
                    if first is not None
                    else None
                ),

                # Nouveau champ : toutes les associations
                classes=classes_data,
            )
        )

    return result

@app.post(
    "/api/subjects",
    response_model=SubjectResponse,
    status_code=201,
)
def create_subject(
    data: SubjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    nom = data.nom.strip()

    category_id = getattr(data, "category_id", None)

    existing = (
        db.query(Subject)
        .filter(Subject.nom == nom)
        .first()
    )

    if existing:
        if existing.is_active:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"Une matiÃ¨re portant le nom Â« {nom} Â» existe dÃ©jÃ . "
                    "Veuillez choisir un autre nom ou modifier la matiÃ¨re existante."
                ),
            )

        # La matiÃ¨re existe mais est inactive :
        # on la rÃ©active et on met Ã  jour ses informations
        # au lieu de crÃ©er un doublon.
        existing.is_active = True
        existing.description = getattr(data, "description", None)
        existing.category_id = category_id
        existing.ordre = getattr(data, "ordre", 0)

        db.commit()
        db.refresh(existing)

        return existing

    subject = Subject(
        nom=nom,
        description=getattr(data, "description", None),
        category_id=category_id,
        ordre=getattr(data, "ordre", 0),
        is_active=getattr(data, "is_active", True),
    )

    db.add(subject)
    db.commit()
    db.refresh(subject)

    return subject

@app.put(
    "/api/subjects/{subject_id}",
    response_model=SubjectResponse,
)
def update_subject(
    subject_id: int,
    data: SubjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id)
        .first()
    )

    if not subject:
        raise HTTPException(
            status_code=404,
            detail="Discipline introuvable.",
        )

    updates = data.model_dump(exclude_unset=True)

    if "nom" in updates:
        nom = str(updates["nom"]).strip()

        duplicate = (
            db.query(Subject)
            .filter(
                Subject.nom == nom,
                Subject.id != subject_id,
            )
            .first()
        )

        if duplicate:
            if duplicate.is_active:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Une autre discipline porte dÃ©jÃ  "
                        "ce nom."
                    ),
                )

            raise HTTPException(
                status_code=400,
                detail=(
                    "Ce nom appartient Ã  une matiÃ¨re supprimÃ©e. "
                    "RÃ©activez-la ou choisissez un autre nom."
                ),
            )

        subject.nom = nom
        updates.pop("nom")

    class_id = updates.pop("class_id", None)

    if class_id is None:
        class_id = updates.pop("classe_id", None)

    coefficient = updates.pop("coefficient", None)

    for key, value in updates.items():
        setattr(subject, key, value)

    if class_id is not None or coefficient is not None:
        if class_id is None:
            association = (
                db.query(ClassSubject)
                .filter(
                    ClassSubject.subject_id == subject_id,
                    ClassSubject.is_active.is_(True),
                )
                .order_by(ClassSubject.id.asc())
                .first()
            )

            if association is not None:
                class_id = association.classe_id

        if class_id is not None:
            classe = (
                db.query(Classroom)
                .filter(
                    Classroom.id == int(class_id),
                )
                .first()
            )

            if not classe:
                raise HTTPException(
                    status_code=404,
                    detail="Classe introuvable.",
                )

            if (
                subject.category_id is not None
                and int(subject.category_id)
                != int(classe.category_id)
            ):
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "La catÃ©gorie de la matiÃ¨re ne "
                        "correspond pas Ã  la catÃ©gorie "
                        "de la classe."
                    ),
                )

            association = (
                db.query(ClassSubject)
                .filter(
                    ClassSubject.subject_id == subject_id,
                    ClassSubject.is_active.is_(True),
                )
                .order_by(ClassSubject.id.asc())
                .first()
            )

            if association is None:
                association = (
                    db.query(ClassSubject)
                    .filter(
                        ClassSubject.subject_id == subject_id,
                        ClassSubject.classe_id == int(class_id),
                    )
                    .first()
                )

            if association is None:
                association = ClassSubject(
                    subject_id=subject_id,
                    classe_id=int(class_id),
                    coefficient=(
                        float(coefficient)
                        if coefficient is not None
                        else 1.0
                    ),
                    ordre=subject.ordre,
                    is_active=True,
                )
                db.add(association)
            else:
                association.classe_id = int(class_id)
                association.ordre = subject.ordre
                association.is_active = True

                if coefficient is not None:
                    association.coefficient = float(
                        coefficient
                    )

    db.commit()
    db.refresh(subject)

    return subject

@app.delete("/api/subjects/{subject_id}")
def delete_subject(
    subject_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    subject = (
        db.query(Subject)
        .filter(Subject.id == subject_id)
        .first()
    )

    if not subject:
        raise HTTPException(
            status_code=404,
            detail="Discipline introuvable.",
        )

    # VÃ©rifie les notes liÃ©es, quel que soit le nom du champ.
    notes_liees = 0

    for champ in ("subject_id", "matiere_id"):
        colonne = getattr(Note, champ, None)

        if colonne is None:
            continue

        notes_liees += (
            db.query(Note)
            .filter(colonne == subject_id)
            .count()
        )

    if notes_liees > 0:
        raise HTTPException(
            status_code=400,
            detail=(
                "Impossible de supprimer cette discipline : "
                f"{notes_liees} note(s) y sont liÃ©es."
            ),
        )

    # Supprime les associations classe-matiÃ¨re.
    db.query(ClassSubject).filter(
        ClassSubject.subject_id == subject_id
    ).delete()

    # Supprime dÃ©finitivement la matiÃ¨re.
    db.delete(subject)
    db.commit()

    return {
        "message": "Discipline supprimÃ©e dÃ©finitivement."
    }

# ============================================================
# ASSOCIATIONS CLASSE-MATIÃˆRE
# ============================================================

@app.post(
    "/api/class-subjects",
    response_model=ClassSubjectResponse,
    status_code=201,
)
def create_class_subject(
    data: ClassSubjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    classe = (
        db.query(Classroom)
        .filter(Classroom.id == data.classe_id)
        .first()
    )

    if not classe:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    subject = (
        db.query(Subject)
        .filter(Subject.id == data.subject_id)
        .first()
    )

    if not subject:
        raise HTTPException(
            status_code=404,
            detail="MatiÃ¨re introuvable.",
        )

    if (
        subject.category_id is not None
        and int(subject.category_id)
        != int(classe.category_id)
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "La catÃ©gorie de la matiÃ¨re ne "
                "correspond pas Ã  la catÃ©gorie "
                "de la classe."
            ),
        )

    existing = (
        db.query(ClassSubject)
        .filter(
            ClassSubject.classe_id == data.classe_id,
            ClassSubject.subject_id == data.subject_id,
        )
        .first()
    )

    # Une mÃªme requÃªte peut Ãªtre envoyÃ©e aprÃ¨s une crÃ©ation
    # ou une modification de matiÃ¨re. On met donc Ã  jour/
    # rÃ©active une association existante au lieu de renvoyer 400.
    if existing is not None:
        existing.ordre = data.ordre
        existing.coefficient = data.coefficient
        existing.is_active = data.is_active

        db.commit()
        db.refresh(existing)

        return existing

    association = ClassSubject(
        classe_id=data.classe_id,
        subject_id=data.subject_id,
        ordre=data.ordre,
        coefficient=data.coefficient,
        is_active=data.is_active,
    )

    db.add(association)
    db.commit()
    db.refresh(association)

    return association

@app.get("/api/classes/{class_id}/subjects")
def get_class_subjects(
    class_id: int,
    mes_matieres: bool = Query(False),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    classe = (
        db.query(Classroom)
        .filter(Classroom.id == class_id)
        .first()
    )

    if not classe:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    rows = (
        db.query(ClassSubject)
        .join(Subject)
        .options(joinedload(ClassSubject.subject))
        .filter(
            ClassSubject.classe_id == class_id,
            ClassSubject.is_active.is_(True),
            Subject.is_active.is_(True),
        )
        .order_by(
            ClassSubject.ordre.asc(),
            Subject.nom.asc(),
        )
        .all()
    )

        # Enseignants de la classe, indexÃ©s par matiÃ¨re
    teachers = (
        db.query(Teacher)
        .join(
            TeacherClass,
            TeacherClass.teacher_id == Teacher.id,
        )
        .filter(
            TeacherClass.classe_id == class_id,
            Teacher.is_active.is_(True),
        )
        .all()
    )

    # Enseignants de la classe (attribution via teacher_classes)
    teachers = (
        db.query(Teacher)
        .join(
            TeacherClass,
            TeacherClass.teacher_id == Teacher.id,
        )
        .filter(
            TeacherClass.classe_id == class_id,
            Teacher.is_active.is_(True),
        )
        .all()
    )

    import unicodedata

    def _norme(texte):
        texte = str(texte or "").strip().lower()
        texte = unicodedata.normalize("NFD", texte)
        return "".join(
            c for c in texte
            if unicodedata.category(c) != "Mn"
        )

    def enseignants_pour_matiere(subject_id, subject_nom):
        """Tous les enseignants de la classe pour cette matiÃ¨re :
        - correspondance par matiere_id, ou
        - par le champ texte matieres (sans accents/casse).
        Repli : tous les enseignants de la classe."""
        noms = []
        cible = _norme(subject_nom)
        for t in teachers:
            correspond = False
            if (
                t.matiere_id
                and subject_id
                and t.matiere_id == subject_id
            ):
                correspond = True
            elif subject_nom and t.matieres:
                matieres = [
                    _norme(m)
                    for m in t.matieres.split(",")
                    if m.strip()
                ]
                if cible in matieres:
                    correspond = True
            if correspond:
                nom = f"{t.prenom} {t.nom}".strip()
                if nom not in noms:
                    noms.append(nom)
        # Aucun repli : si aucun enseignant ne correspond
        # Ã  cette matiÃ¨re, la cellule reste vide.
        return ", ".join(noms)

    if mes_matieres:
        from models.teacher import Teacher as _Ens, TeacherClass as _EnsCl
        _moi = db.query(_Ens).filter(
            _Ens.matricule == str(current_user.username).strip(),
            _Ens.is_active.is_(True),
        ).first()
        if _moi is not None:
            _affecte = db.query(_EnsCl).filter(
                _EnsCl.teacher_id == _moi.id,
                _EnsCl.classe_id == class_id,
            ).first()
            teachers = [_moi] if _affecte else []
            rows = [
                r for r in rows
                if enseignants_pour_matiere(
                    r.subject_id,
                    r.subject.nom if r.subject else "",
                )
            ]

    return [
        {
            "id": r.id,
            "classe_id": r.classe_id,
            "subject_id": r.subject_id,
            "subject_nom": r.subject.nom if r.subject else None,
            "subject_description": (
                r.subject.description if r.subject else None
            ),
            "enseignant": enseignants_pour_matiere(
                r.subject_id,
                r.subject.nom if r.subject else "",
            ),
            "ordre": r.ordre,
            "coefficient": r.coefficient,
            "is_active": r.is_active,
        }
        for r in rows
    ]

@app.put(
    "/api/class-subjects/{association_id}",
    response_model=ClassSubjectResponse,
)
def update_class_subject(
    association_id: int,
    data: ClassSubjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    association = (
        db.query(ClassSubject)
        .filter(ClassSubject.id == association_id)
        .first()
    )

    if not association:
        raise HTTPException(
            status_code=404,
            detail=(
                "Association classe/matiÃ¨re introuvable."
            ),
        )

    updates = data.model_dump(exclude_unset=True)

    new_classe_id = updates.get(
        "classe_id",
        association.classe_id,
    )

    classe = (
        db.query(Classroom)
        .filter(Classroom.id == int(new_classe_id))
        .first()
    )

    if not classe:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    subject = (
        db.query(Subject)
        .filter(Subject.id == association.subject_id)
        .first()
    )

    if not subject:
        raise HTTPException(
            status_code=404,
            detail="MatiÃ¨re introuvable.",
        )

    if (
        subject.category_id is not None
        and int(subject.category_id)
        != int(classe.category_id)
    ):
        raise HTTPException(
            status_code=400,
            detail=(
                "La catÃ©gorie de la matiÃ¨re ne "
                "correspond pas Ã  la catÃ©gorie "
                "de la classe."
            ),
        )

    if int(new_classe_id) != association.classe_id:
        existing = (
            db.query(ClassSubject)
            .filter(
                ClassSubject.classe_id == int(new_classe_id),
                ClassSubject.subject_id == association.subject_id,
                ClassSubject.id != association_id,
            )
            .first()
        )

        if existing is not None:
            existing.ordre = updates.get(
                "ordre",
                association.ordre,
            )
            existing.coefficient = updates.get(
                "coefficient",
                association.coefficient,
            )
            existing.is_active = updates.get(
                "is_active",
                association.is_active,
            )

            association.is_active = False

            db.commit()
            db.refresh(existing)

            return existing

        association.classe_id = int(new_classe_id)

    if "coefficient" in updates:
        association.coefficient = float(
            updates["coefficient"]
        )

    if "ordre" in updates:
        association.ordre = int(updates["ordre"])

    if "is_active" in updates:
        association.is_active = bool(
            updates["is_active"]
        )

    db.commit()
    db.refresh(association)

    return association

@app.delete("/api/class-subjects/{association_id}")
def delete_class_subject(
    association_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    association = (
        db.query(ClassSubject)
        .filter(ClassSubject.id == association_id)
        .first()
    )

    if not association:
        raise HTTPException(
            status_code=404,
            detail=(
                "Association classe/matiÃ¨re introuvable."
            ),
        )

    association.is_active = False
    db.commit()

    return {
        "message": (
            "Discipline retirÃ©e de la classe avec succÃ¨s."
        )
    }

# ============================================================
# RÃˆGLES PAR CLASSE
# ============================================================

@app.get("/api/class-evaluation-rules")
def get_class_evaluation_rules(
    class_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(ClassEvaluationRule)

    if class_id is not None:
        query = query.filter(
            ClassEvaluationRule.classe_id == class_id
        )

    rules = (
        query
        .order_by(
            ClassEvaluationRule.classe_id.asc(),
            ClassEvaluationRule.ordre.asc(),
            ClassEvaluationRule.id.asc(),
        )
        .all()
    )

    result = []

    for rule in rules:
        classe = (
            db.query(Classroom)
            .filter(Classroom.id == rule.classe_id)
            .first()
        )

        category = None
        if classe is not None and classe.category_id is not None:
            category = (
                db.query(ClassCategory)
                .filter(ClassCategory.id == classe.category_id)
                .first()
            )

        result.append(
            {
                "id": rule.id,
                "classe_id": rule.classe_id,
                "classe_nom": classe.nom if classe else None,
                "categorie_classe": category.nom if category else None,
                "code": rule.code,
                "note_min": rule.note_min,
                "note_max": rule.note_max,
                "appreciation": rule.appreciation,
                "ordre": rule.ordre,
                "is_active": rule.is_active,
            }
        )

    return result

@app.post(
    "/api/class-evaluation-rules",
    response_model=ClassEvaluationRuleResponse,
    status_code=201,
)
def create_class_evaluation_rule(
    data: ClassEvaluationRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    classe = (
        db.query(Classroom)
        .filter(Classroom.id == data.classe_id)
        .first()
    )

    if not classe:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    code = data.code.upper() if data.code else None

    if code:
        duplicate = (
            db.query(ClassEvaluationRule)
            .filter(
                ClassEvaluationRule.classe_id == data.classe_id,
                ClassEvaluationRule.code == code,
            )
            .first()
        )

        if duplicate:
            raise HTTPException(
                status_code=409,
                detail="Ce code existe dÃ©jÃ  pour cette classe.",
            )

    rule = ClassEvaluationRule(
        classe_id=data.classe_id,
        code=code,
        note_min=data.note_min,
        note_max=data.note_max,
        appreciation=data.appreciation.strip(),
        ordre=data.ordre,
        is_active=data.is_active,
    )

    db.add(rule)
    db.commit()
    db.refresh(rule)

    return rule

@app.put(
    "/api/class-evaluation-rules/{rule_id}",
    response_model=ClassEvaluationRuleResponse,
)
def update_class_evaluation_rule(
    rule_id: int,
    data: ClassEvaluationRuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = (
        db.query(ClassEvaluationRule)
        .filter(ClassEvaluationRule.id == rule_id)
        .first()
    )

    if not rule:
        raise HTTPException(
            status_code=404,
            detail="RÃ¨gle de classe introuvable.",
        )

    updates = data.model_dump(exclude_unset=True)

    if "code" in updates and updates["code"]:
        updates["code"] = updates["code"].upper()

    if "classe_id" in updates:
        classe = (
            db.query(Classroom)
            .filter(Classroom.id == updates["classe_id"])
            .first()
        )

        if not classe:
            raise HTTPException(
                status_code=404,
                detail="Classe introuvable.",
            )

    final_data = {
        "classe_id": rule.classe_id,
        "code": rule.code,
        "note_min": rule.note_min,
        "note_max": rule.note_max,
        "appreciation": rule.appreciation,
        "ordre": rule.ordre,
        "is_active": rule.is_active,
    }

    final_data.update(updates)

    if (
        final_data["code"]
        and db.query(ClassEvaluationRule)
        .filter(
            ClassEvaluationRule.id != rule_id,
            ClassEvaluationRule.classe_id
            == final_data["classe_id"],
            ClassEvaluationRule.code
            == final_data["code"],
        )
        .first()
    ):
        raise HTTPException(
            status_code=409,
            detail="Ce code existe dÃ©jÃ  pour cette classe.",
        )

    for key, value in updates.items():
        setattr(rule, key, value)

    db.commit()
    db.refresh(rule)

    return rule

@app.delete("/api/class-evaluation-rules/{rule_id}")
def delete_class_evaluation_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = (
        db.query(ClassEvaluationRule)
        .filter(ClassEvaluationRule.id == rule_id)
        .first()
    )

    if not rule:
        raise HTTPException(
            status_code=404,
            detail="RÃ¨gle de classe introuvable.",
        )

    db.delete(rule)
    db.commit()

    return {"message": "RÃ¨gle supprimÃ©e avec succÃ¨s."}

@app.get(
    "/api/classes/{class_id}/evaluation-config",
    response_model=ClassEvaluationConfigResponse,
)
def get_class_evaluation_config(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    classe = (
        db.query(Classroom)
        .options(joinedload(Classroom.category))
        .filter(Classroom.id == class_id)
        .first()
    )

    if not classe:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    rules = (
        db.query(ClassEvaluationRule)
        .filter(
            ClassEvaluationRule.classe_id == class_id,
            ClassEvaluationRule.is_active.is_(True),
        )
        .order_by(
            ClassEvaluationRule.ordre.asc(),
            ClassEvaluationRule.id.asc(),
        )
        .all()
    )

    return {
        "classe_id": classe.id,
        "classe_nom": classe.nom,
        "categorie_classe": (
            classe.category.nom
            if classe.category
            else None
        ),
        "rules": rules,
    }

@app.get("/api/evaluation/calculate")
def calculate_appreciation(
    class_id: int,
    value: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    classe = (
        db.query(Classroom)
        .filter(Classroom.id == class_id)
        .first()
    )

    if not classe:
        raise HTTPException(
            status_code=404,
            detail="Classe introuvable.",
        )

    value = value.strip()

    try:
        numeric_value = float(value)

        if not 0 <= numeric_value <= 20:
            raise ValueError

        rule = get_class_rule(
            db,
            class_id,
            numeric_value,
            None,
        )

        return {
            "classe_id": classe.id,
            "classe_nom": classe.nom,
            "value": numeric_value,
            "rule_id": rule.id if rule else None,
            "appreciation": (
                rule.appreciation
                if rule
                else None
            ),
        }

    except ValueError:
        code = value.upper()

        rule = get_class_rule(
            db,
            class_id,
            None,
            code,
        )

        return {
            "classe_id": classe.id,
            "classe_nom": classe.nom,
            "value": code,
            "rule_id": rule.id if rule else None,
            "appreciation": (
                rule.appreciation
                if rule
                else None
            ),
        }

def generate_teacher_matricule(db: Session) -> str:
    last_teacher = (
        db.query(Teacher)
        .order_by(Teacher.id.desc())
        .first()
    )

    next_number = (
        int(last_teacher.id) + 1
        if last_teacher
        else 1
    )

    return f"EN-{next_number:04d}"

# ============================================================
# ENSEIGNANTS
# ============================================================

@app.get(
    "/api/teachers",
    response_model=list[TeacherResponse],
)
def get_teachers(
    classe_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Teacher)

    if classe_id is not None:
        query = query.filter(
            Teacher.classe_id == classe_id
        )

    teachers = (
        query
        .filter(Teacher.is_active.is_(True))
        .order_by(Teacher.nom.asc(), Teacher.prenom.asc())
        .all()
    )

    resultats = []
    for t in teachers:
        classes_ids = [
            assoc.classe_id
            for assoc in db.query(TeacherClass)
            .filter(TeacherClass.teacher_id == t.id)
            .all()
        ]
        if not classes_ids and t.classe_id:
            classes_ids = [t.classe_id]
        resultats.append({
            "id": t.id,
            "matricule": t.matricule,
            "nom": t.nom,
            "prenom": t.prenom,
            "telephone": t.telephone,
            "email": t.email,
            "numero_compte": t.numero_compte,
            "date_recrutee": t.date_recrutee,
            "salaire_net": t.salaire_net,
            "diplome_1": t.diplome_1,
            "diplome_2": t.diplome_2,
            "diplome_3": t.diplome_3,
            "diplome_4": t.diplome_4,
            "classe_id": t.classe_id,
            "classes_ids": classes_ids,
            "is_active": t.is_active,
            "matieres": t.matieres,
            "matiere_id": t.matiere_id,
        })
    return resultats

@app.post(
    "/api/teachers",
    response_model=TeacherResponse,
    status_code=201,
)
def create_teacher(
    data: TeacherCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if data.classe_id is not None:
        classe = (
            db.query(Classroom)
            .filter(Classroom.id == data.classe_id)
            .first()
        )

        if not classe:
            raise HTTPException(
                status_code=404,
                detail="Classe introuvable.",
            )

    if data.matiere_id is not None:
        matiere = (
            db.query(Subject)
            .filter(Subject.id == data.matiere_id)
            .first()
        )

        if not matiere:
            raise HTTPException(
                status_code=404,
                detail="MatiÃ¨re introuvable.",
            )

    matieres_str = (
        ",".join(data.matieres)
        if data.matieres
        else None
    )

    teacher = Teacher(
        nom=data.nom.strip(),
        prenom=data.prenom.strip(),
        telephone=data.telephone,
        email=data.email,
        numero_compte=data.numero_compte,
        date_recrutee=data.date_recrutee,
        salaire_net=data.salaire_net,
        diplome_1=data.diplome_1,
        diplome_2=data.diplome_2,
        diplome_3=data.diplome_3,
        diplome_4=data.diplome_4,
        classe_id=data.classe_id,
        is_active=data.is_active,
        matieres=matieres_str,
        matiere_id=data.matiere_id,
        matricule=generate_teacher_matricule(db),
    )

    db.add(teacher)
    db.commit()
    db.refresh(teacher)

    classes_ids = data.classes_ids or (
        [data.classe_id] if data.classe_id else []
    )
    for cid in classes_ids:
        cid = int(cid)
        if not db.query(Classroom).filter(Classroom.id == cid).first():
            continue
        existe = (
            db.query(TeacherClass)
            .filter(
                TeacherClass.teacher_id == teacher.id,
                TeacherClass.classe_id == cid,
            )
            .first()
        )
        if not existe:
            db.add(TeacherClass(
                teacher_id=teacher.id,
                classe_id=cid,
            ))
    if classes_ids:
        teacher.classe_id = int(classes_ids[0])
    db.commit()
    db.refresh(teacher)

    return teacher

@app.put(
    "/api/teachers/{teacher_id}",
    response_model=TeacherResponse,
)
def update_teacher(
    teacher_id: int,
    data: TeacherUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    teacher = (
        db.query(Teacher)
        .filter(Teacher.id == teacher_id)
        .first()
    )

    if not teacher:
        raise HTTPException(
            status_code=404,
            detail="Enseignant introuvable.",
        )

    updates = data.model_dump(exclude_unset=True)
    classes_ids = updates.pop("classes_ids", None)

    if "classe_id" in updates and updates["classe_id"] is not None:
        classe = (
            db.query(Classroom)
            .filter(Classroom.id == updates["classe_id"])
            .first()
        )

        if not classe:
            raise HTTPException(
                status_code=404,
                detail="Classe introuvable.",
            )

    if "matiere_id" in updates and updates["matiere_id"] is not None:
        matiere = (
            db.query(Subject)
            .filter(Subject.id == updates["matiere_id"])
            .first()
        )

        if not matiere:
            raise HTTPException(
                status_code=404,
                detail="MatiÃ¨re introuvable.",
            )

    if "matricule" in updates and updates["matricule"] is not None:
        existing_matricule = (
            db.query(Teacher)
            .filter(
                Teacher.matricule == updates["matricule"],
                Teacher.id != teacher_id,
                Teacher.is_active.is_(True),
            )
            .first()
        )

        if existing_matricule:
            raise HTTPException(
                status_code=409,
                detail="Ce matricule est dÃ©jÃ  utilisÃ© par un autre enseignant.",
            )

            
    if "matieres" in updates:
        matieres_value = updates["matieres"]

        if isinstance(matieres_value, list):
            updates["matieres"] = (
                ",".join(matieres_value)
                if matieres_value
                else None
            )

    for key, value in updates.items():
        setattr(teacher, key, value)

    if classes_ids is not None:
        ids_valides = []
        for cid in classes_ids:
            cid = int(cid)
            if db.query(Classroom).filter(Classroom.id == cid).first():
                ids_valides.append(cid)
        db.query(TeacherClass).filter(
            TeacherClass.teacher_id == teacher.id
        ).delete()
        for cid in ids_valides:
            db.add(TeacherClass(
                teacher_id=teacher.id,
                classe_id=cid,
            ))
        teacher.classe_id = ids_valides[0] if ids_valides else None

    db.commit()
    db.refresh(teacher)

    classes_ids_result = [
        assoc.classe_id
        for assoc in db.query(TeacherClass)
        .filter(TeacherClass.teacher_id == teacher.id)
        .all()
    ]

    return {
        "id": teacher.id,
        "matricule": teacher.matricule,
        "nom": teacher.nom,
        "prenom": teacher.prenom,
        "telephone": teacher.telephone,
        "email": teacher.email,
        "numero_compte": teacher.numero_compte,
        "date_recrutee": teacher.date_recrutee,
        "salaire_net": teacher.salaire_net,
        "diplome_1": teacher.diplome_1,
        "diplome_2": teacher.diplome_2,
        "diplome_3": teacher.diplome_3,
        "diplome_4": teacher.diplome_4,
        "classe_id": teacher.classe_id,
        "classes_ids": classes_ids_result,
        "is_active": teacher.is_active,
        "matieres": teacher.matieres,
        "matiere_id": teacher.matiere_id,
    }

@app.delete("/api/teachers/{teacher_id}")
def delete_teacher(
    teacher_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    teacher = (
        db.query(Teacher)
        .filter(Teacher.id == teacher_id)
        .first()
    )

    if not teacher:
        raise HTTPException(
            status_code=404,
            detail="Enseignant introuvable.",
        )

    teacher.is_active = False
    db.commit()

    return {"message": "Enseignant dÃ©sactivÃ© avec succÃ¨s."}

# ============================================================
# Ã‰LÃˆVES
# ============================================================

@app.get(
    "/api/students",
    response_model=list[StudentResponse],
)
def get_students(
    response: Response,
    page: int = Query(1, ge=1),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = Query(None),
    classe_id: Optional[int] = Query(None),
    classe_ids: Optional[str] = Query(None),
    school_year_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(Student)
        .options(
            joinedload(Student.classe),
            joinedload(Student.school_year),
        )
        .filter(Student.is_active.is_(True))
    )

    if search and search.strip():
        terme = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Student.nom.ilike(terme),
                Student.prenom.ilike(terme),
                Student.matricule.ilike(terme),
            )
        )

    if classe_ids:
        ids_cls = [int(x) for x in classe_ids.split(",") if x.strip().isdigit()]
        if ids_cls:
            query = query.filter(Student.classe_id.in_(ids_cls))

    if classe_id is not None:
        query = query.filter(
            Student.classe_id == classe_id
        )

    if school_year_id is not None:
        query = query.filter(
            Student.school_year_id == school_year_id
        )

    total = query.count()

    students = (
        query.order_by(
            Student.nom.asc(),
            Student.prenom.asc(),
        )
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )

    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Page"] = str(page)
    response.headers["X-Limit"] = str(limit)

    return students

@app.get("/api/students/count")
def get_students_count(
    search: Optional[str] = Query(None),
    classe_id: Optional[int] = Query(None),
    classe_ids: Optional[str] = Query(None),
    school_year_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Student).filter(
        Student.is_active.is_(True)
    )

    if search and search.strip():
        terme = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Student.nom.ilike(terme),
                Student.prenom.ilike(terme),
                Student.matricule.ilike(terme),
            )
        )

    if classe_ids:
        ids_cls = [int(x) for x in classe_ids.split(",") if x.strip().isdigit()]
        if ids_cls:
            query = query.filter(Student.classe_id.in_(ids_cls))

    if classe_id is not None:
        query = query.filter(
            Student.classe_id == classe_id
        )

    if school_year_id is not None:
        query = query.filter(
            Student.school_year_id == school_year_id
        )

    return {"total": query.count()}

@app.get(
    "/api/students/{student_id}",
    response_model=StudentResponse,
)
def get_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = (
        db.query(Student)
        .options(
            joinedload(Student.classe),
            joinedload(Student.school_year),
        )
        .filter(Student.id == student_id)
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Ã‰lÃ¨ve introuvable.",
        )

    return student

def _generer_code_eleve(db):
    """CODE ELEVE V1 : gÃ©nÃ¨re un code unique Ã  7 chiffres."""
    while True:
        candidat = "".join(
            str(random.randint(0, 9)) for _ in range(7)
        )
        existe = (
            db.query(Student)
            .filter(Student.code == candidat)
            .first()
        )
        if not existe:
            return candidat

@app.post(
    "/api/students",
    response_model=StudentResponse,
    status_code=201,
)
def create_student(
    nom: str = Form(...),
    prenom: str = Form(...),
    matricule: Optional[str] = Form(None),
    date_naissance: Optional[str] = Form(None),
    lieu_naissance: Optional[str] = Form(None),
    sexe: Optional[str] = Form(None),
    adresse: Optional[str] = Form(None),
    parent_full_name: Optional[str] = Form(None),
    telephone_parent_a: Optional[str] = Form(None),
    telephone_parent_b: Optional[str] = Form(None),
    whatsapp_parent: Optional[str] = Form(None),
    etablissement_origine: Optional[str] = Form(None),
    classe_id: Optional[str] = Form(None),
    school_year_id: Optional[str] = Form(None),
    mode_paiement: Optional[str] = Form(None),
    coranique_inclus: Optional[str] = Form(None),
    garderie: Optional[int] = Form(None),
    garderie_inclus: Optional[str] = Form(None),
    remise_50: Optional[str] = Form(None),
    remise_verrouillee: Optional[str] = Form(None),
    ecolage_final: Optional[str] = Form(None),
    photo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    nom = nom.strip()
    prenom = prenom.strip()

    if len(nom) < 2 or len(prenom) < 2:
        raise HTTPException(
            status_code=400,
            detail="Le nom et le prÃ©nom doivent contenir au moins 2 caractÃ¨res.",
        )

    classe_id_value = parse_optional_int(classe_id)
    school_year_id_value = parse_optional_int(school_year_id)
    date_naissance_value = parse_optional_date(date_naissance)

    matricule_value = (matricule or "").strip() or None


    if matricule_value:
        existing = (
            db.query(Student)
            .filter(Student.matricule == matricule_value)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail="Ce matricule est dÃ©jÃ  utilisÃ©.",
            )

    if classe_id_value is not None:
        if not (
            db.query(Classroom)
            .filter(
                Classroom.id == classe_id_value,
                Classroom.is_active.is_(True),
            )
            .first()
        ):
            raise HTTPException(
                status_code=400,
                detail="La classe sÃ©lectionnÃ©e est invalide.",
            )

    if school_year_id_value is not None:
        if not (
            db.query(SchoolYear)
            .filter(
                SchoolYear.id == school_year_id_value,
                SchoolYear.is_active.is_(True),
            )
            .first()
        ):
            raise HTTPException(
                status_code=400,
                detail="L'annÃ©e scolaire sÃ©lectionnÃ©e est invalide.",
            )

    photo_path = save_student_photo(photo) if photo else None

    student = Student(
        matricule=(
            matricule_value
            or generate_student_matricule(db)
        ),
        nom=nom,
        prenom=prenom,
        date_naissance=date_naissance_value,
        lieu_naissance=normalize_text(lieu_naissance),
        sexe=normalize_text(sexe),
        adresse=normalize_text(adresse),
        telephone_parent_a=normalize_text(telephone_parent_a),
        telephone_parent_b=normalize_text(telephone_parent_b),
        whatsapp_parent=normalize_text(whatsapp_parent),
        etablissement_origine=normalize_text(
            etablissement_origine
        ),
        classe_id=classe_id_value,
        school_year_id=school_year_id_value,
        mode_paiement=normalize_text(mode_paiement),
        photo=photo_path,
        is_active=True,
    )
    student.coranique_inclus = (
        (coranique_inclus or "false").strip().lower()
        in ("true", "1", "yes")
    )
    student.garderie = garderie if garderie is not None else 0
    student.garderie_inclus = (
        (garderie_inclus or "false").strip().lower()
        in ("true", "1", "yes")
    )

    student.remise_50 = (
        remise_50 or "false"
    ).strip().lower() in ("true", "1", "yes")
    student.remise_verrouillee = (
        remise_verrouillee or "true"
    ).strip().lower() in ("true", "1", "yes")

    try:
        student.ecolage_final = float(
            (ecolage_final or "0").replace(",", "").replace(" ", "") or 0
        )
    except ValueError:
        student.ecolage_final = 0.0

    try:
        db.add(student)
        db.commit()
        db.refresh(student)
        # CODE ELEVE V1
        student.code = _generer_code_eleve(db)
        db.add(Inscription(
            student_id=student.id,
            code=student.code,
            classe_id=student.classe_id,
            school_year_id=student.school_year_id,
        ))
        db.commit()
    except IntegrityError as exc:
        db.rollback()

        if photo_path:
            delete_student_photo(photo_path)

        raise HTTPException(
            status_code=409,
            detail="Impossible de gÃ©nÃ©rer un matricule unique.",
        ) from exc

    return (
        db.query(Student)
        .options(
            joinedload(Student.classe),
            joinedload(Student.school_year),
        )
        .filter(Student.id == student.id)
        .first()
    )

@app.put(
    "/api/students/{student_id}",
    response_model=StudentResponse,
)
def update_student(
    student_id: int,
    nom: str = Form(...),
    prenom: str = Form(...),
    matricule: Optional[str] = Form(None),
    date_naissance: Optional[str] = Form(None),
    lieu_naissance: Optional[str] = Form(None),
    sexe: Optional[str] = Form(None),
    adresse: Optional[str] = Form(None),
    parent_full_name: Optional[str] = Form(None),
    telephone_parent_a: Optional[str] = Form(None),
    telephone_parent_b: Optional[str] = Form(None),
    whatsapp_parent: Optional[str] = Form(None),
    etablissement_origine: Optional[str] = Form(None),
    classe_id: Optional[str] = Form(None),
    school_year_id: Optional[str] = Form(None),
    mode_paiement: Optional[str] = Form(None),
    remise: Optional[int] = Form(None),
    remove_photo: Optional[str] = Form("false"),
    coranique_inclus: Optional[str] = Form("false"),
    garderie: Optional[int] = Form(None),
    garderie_inclus: Optional[str] = Form(None),
    remise_50: Optional[str] = Form(None),
    remise_verrouillee: Optional[str] = Form(None),
    ecolage_final: Optional[str] = Form(None),
    arret_cours: Optional[str] = Form("false"),
    photo: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = (
        db.query(Student)
        .filter(Student.id == student_id)
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Ã‰lÃ¨ve introuvable.",
        )

    nom = nom.strip()
    prenom = prenom.strip()

    if len(nom) < 2 or len(prenom) < 2:
        raise HTTPException(
            status_code=400,
            detail="Le nom et le prÃ©nom doivent contenir au moins 2 caractÃ¨res.",
        )

    classe_id_value = parse_optional_int(classe_id)
    school_year_id_value = parse_optional_int(school_year_id)
    date_naissance_value = parse_optional_date(date_naissance)

    matricule_value = (matricule or "").strip() or None

    student.coranique_inclus = (
        (coranique_inclus or "false").strip().lower()
        in ("true", "1", "yes")
    )
    if garderie is not None:
        student.garderie = garderie
    student.garderie_inclus = (
        (garderie_inclus or "false").strip().lower()
        in ("true", "1", "yes")
    )

    print(
        "DEBUG update_student: "
        f"remise_50={remise_50!r} "
        f"remise_verrouillee={remise_verrouillee!r}"
    )

    if remise_50 is not None:
        student.remise_50 = (
            remise_50 or "false"
        ).strip().lower() in ("true", "1", "yes")
    if remise_verrouillee is not None:
        student.remise_verrouillee = (
            remise_verrouillee or "true"
        ).strip().lower() in ("true", "1", "yes")

    if ecolage_final is not None:
        try:
            student.ecolage_final = float(
                (ecolage_final or "0").replace(",", "").replace(" ", "") or 0
            )
        except ValueError:
            pass

    student.arret_cours = (
        (arret_cours or "false").strip().lower()
        in ("true", "1", "yes")
    )

    if matricule_value and matricule_value != student.matricule:
        existing = (
            db.query(Student)
            .filter(
                Student.matricule == matricule_value,
                Student.id != student_id,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail="Ce matricule est dÃ©jÃ  utilisÃ© par un autre Ã©lÃ¨ve.",
            )

    if classe_id_value is not None:
        if not (
            db.query(Classroom)
            .filter(
                Classroom.id == classe_id_value,
                Classroom.is_active.is_(True),
            )
            .first()
        ):
            raise HTTPException(
                status_code=400,
                detail="La classe sÃ©lectionnÃ©e est invalide.",
            )

    if school_year_id_value is not None:
        if not (
            db.query(SchoolYear)
            .filter(
                SchoolYear.id == school_year_id_value,
                SchoolYear.is_active.is_(True),
            )
            .first()
        ):
            raise HTTPException(
                status_code=400,
                detail="L'annÃ©e scolaire sÃ©lectionnÃ©e est invalide.",
            )

    student.nom = nom
    student.prenom = prenom
    if matricule_value:
        student.matricule = matricule_value
    student.date_naissance = date_naissance_value
    student.lieu_naissance = normalize_text(lieu_naissance)
    student.sexe = normalize_text(sexe)
    student.adresse = normalize_text(adresse)
    student.parent_full_name = normalize_text(parent_full_name)
    student.telephone_parent_a = normalize_text(
        telephone_parent_a
    )
    student.telephone_parent_b = normalize_text(
        telephone_parent_b
    )
    student.whatsapp_parent = normalize_text(
        whatsapp_parent
    )
    student.etablissement_origine = normalize_text(
        etablissement_origine
    )
    # CODE ELEVE V2 : les valeurs vides ne modifient
    # plus la classe ni l'annÃ©e de l'Ã©lÃ¨ve.
    ancienne_classe = student.classe_id
    ancienne_annee = student.school_year_id

    if classe_id_value is not None:
        student.classe_id = classe_id_value
    if school_year_id_value is not None:
        student.school_year_id = school_year_id_value
    student.mode_paiement = normalize_text(mode_paiement)
    student.remise = remise if remise is not None else student.remise

    remove_photo_value = (
        str(remove_photo).lower() == "true"
    )

    if remove_photo_value:
        delete_student_photo(student.photo)
        student.photo = None

    if photo:
        delete_student_photo(student.photo)
        student.photo = save_student_photo(photo)

    try:
        # CODE ELEVE V2 : nouveau code UNIQUEMENT si
        # classe ET annÃ©e sont renseignÃ©es ET diffÃ©rentes.
        if (
            student.classe_id is not None
            and student.school_year_id is not None
            and (
                student.classe_id != ancienne_classe
                or student.school_year_id != ancienne_annee
            )
        ):
            nouveau_code = _generer_code_eleve(db)
            student.code = nouveau_code
            db.add(Inscription(
                student_id=student.id,
                code=nouveau_code,
                classe_id=student.classe_id,
                school_year_id=student.school_year_id,
            ))
        db.commit()
    except Exception:
        db.rollback()
        raise

    return (
        db.query(Student)
        .options(
            joinedload(Student.classe),
            joinedload(Student.school_year),
        )
        .filter(Student.id == student_id)
        .first()
    )

@app.put(
    "/api/students/{student_id}/code-actif"
)
def set_code_actif(
    student_id: int,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    DÃ©finit le code actif de l'Ã©lÃ¨ve.
    payload : {"inscription_id": int ou None}
    """
    student = (
        db.query(Student)
        .filter(Student.id == student_id)
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Ã‰lÃ¨ve introuvable.",
        )

    inscription_id = payload.get(
        "inscription_id"
    )

    if inscription_id is None:
        student.code_actif_id = None
    else:
        inscription = (
            db.query(Inscription)
            .filter(
                Inscription.id == inscription_id,
                Inscription.student_id
                == student_id,
            )
            .first()
        )

        if not inscription:
            raise HTTPException(
                status_code=404,
                detail="Inscription introuvable "
                "pour cet Ã©lÃ¨ve.",
            )

        student.code_actif_id = inscription_id

    db.commit()

    return {
        "detail": "Code actif mis Ã  jour.",
        "code_actif_id": student.code_actif_id,
    }

@app.delete(
    "/api/students/{student_id}/inscriptions/{inscription_id}"
)
def delete_student_inscription(
    student_id: int,
    inscription_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Supprime une inscription (un code Ã©lÃ¨ve).

    Le code actuel de l'Ã©lÃ¨ve est mis Ã  jour avec le
    dernier code restant, ou vidÃ© s'il n'en reste aucun.
    """
    student = (
        db.query(Student)
        .filter(Student.id == student_id)
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Ã‰lÃ¨ve introuvable.",
        )

    inscription = (
        db.query(Inscription)
        .filter(
            Inscription.id == inscription_id,
            Inscription.student_id == student_id,
        )
        .first()
    )

    if not inscription:
        raise HTTPException(
            status_code=404,
            detail="Inscription introuvable pour cet Ã©lÃ¨ve.",
        )

    db.delete(inscription)
    db.flush()

    derniere = (
        db.query(Inscription)
        .filter(Inscription.student_id == student_id)
        .order_by(Inscription.id.desc())
        .first()
    )

    student.code = (
        derniere.code if derniere else None
    )

    db.commit()

    return {
        "detail": "Code supprimÃ©.",
        "code_actuel": student.code,
    }

@app.delete("/api/students/{student_id}")
def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = (
        db.query(Student)
        .filter(Student.id == student_id)
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Ã‰lÃ¨ve introuvable.",
        )

    # Suppression logique : l'Ã©lÃ¨ve est dÃ©sactivÃ©,
    # ses Ã©valuations et paiements restent traÃ§ables.
    student.is_active = False
    db.commit()

    return {"detail": "Ã‰lÃ¨ve supprimÃ©."}

# ============================================================
# Ã‰VALUATIONS DES Ã‰LÃˆVES
# ============================================================

@app.get(
    "/api/student-evaluations",
    response_model=list[StudentEvaluationResponse],
)
def get_student_evaluations(
    student_id: Optional[int] = Query(None, gt=0),
    classe_id: Optional[int] = Query(None, gt=0),
    subject_id: Optional[int] = Query(None, gt=0),
    school_year_id: Optional[int] = Query(None, gt=0),
    bimestre: Optional[int] = Query(None, ge=1, le=5),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = (
        db.query(StudentEvaluation)
        .options(
            joinedload(StudentEvaluation.student),
            joinedload(StudentEvaluation.classe),
            joinedload(StudentEvaluation.subject),
        )
        .filter(StudentEvaluation.is_active.is_(True))
    )

    filters = {
        StudentEvaluation.student_id: student_id,
        StudentEvaluation.classe_id: classe_id,
        StudentEvaluation.subject_id: subject_id,
        StudentEvaluation.school_year_id: school_year_id,
        StudentEvaluation.bimestre: bimestre,
    }

    for column, value in filters.items():
        if value is not None:
            query = query.filter(column == value)

    evaluations = (
        query
        .order_by(
            StudentEvaluation.student_id.asc(),
            StudentEvaluation.subject_id.asc(),
            StudentEvaluation.bimestre.asc(),
        )
        .all()
    )

    return [
        evaluation_response_data(item)
        for item in evaluations
    ]

@app.post(
    "/api/student-evaluations",
    response_model=StudentEvaluationResponse,
    status_code=201,
)
def create_student_evaluation(
    data: StudentEvaluationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = (
        db.query(Student)
        .filter(
            Student.id == data.student_id,
            Student.is_active.is_(True),
        )
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Ã‰lÃ¨ve introuvable ou inactif.",
        )

    classe, subject, _ = validate_class_subject(
        db,
        data.classe_id,
        data.subject_id,
    )

    school_year = (
        db.query(SchoolYear)
        .filter(
            SchoolYear.id == data.school_year_id,
            SchoolYear.is_active.is_(True),
        )
        .first()
    )

    if not school_year:
        raise HTTPException(
            status_code=404,
            detail="AnnÃ©e scolaire introuvable ou inactive.",
        )

    if (
        student.classe_id is not None
        and student.classe_id != data.classe_id
    ):
        raise HTTPException(
            status_code=400,
            detail="La classe ne correspond pas Ã  celle de l'Ã©lÃ¨ve.",
        )

    code = data.code.upper() if data.code else None

    rule = get_class_rule(
        db,
        data.classe_id,
        data.value,
        code,
    )

    if rule is None:
        raise HTTPException(
            status_code=400,
            detail="Aucune rÃ¨gle ne correspond Ã  cette Ã©valuation.",
        )

    existing = (
        db.query(StudentEvaluation)
        .filter(
            StudentEvaluation.student_id == data.student_id,
            StudentEvaluation.classe_id == data.classe_id,
            StudentEvaluation.subject_id == data.subject_id,
            StudentEvaluation.school_year_id
            == data.school_year_id,
            StudentEvaluation.bimestre == data.bimestre,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Une Ã©valuation existe dÃ©jÃ  pour ce bimestre.",
        )

    evaluation = StudentEvaluation(
        student_id=data.student_id,
        classe_id=data.classe_id,
        subject_id=data.subject_id,
        school_year_id=data.school_year_id,
        bimestre=data.bimestre,
        value=data.value,
        code=code,
        appreciation=rule.appreciation,
        rule_id=rule.id,
        commentaire=data.commentaire,
        is_active=True,
    )

    try:
        db.add(evaluation)
        db.commit()
        db.refresh(evaluation)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Cette Ã©valuation existe dÃ©jÃ .",
        ) from exc

    evaluation = (
        db.query(StudentEvaluation)
        .options(
            joinedload(StudentEvaluation.student),
            joinedload(StudentEvaluation.classe),
            joinedload(StudentEvaluation.subject),
        )
        .filter(StudentEvaluation.id == evaluation.id)
        .first()
    )

    return evaluation_response_data(evaluation)

@app.put(
    "/api/student-evaluations/{evaluation_id}",
    response_model=StudentEvaluationResponse,
)
def update_student_evaluation(
    evaluation_id: int,
    data: StudentEvaluationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    evaluation = (
        db.query(StudentEvaluation)
        .filter(StudentEvaluation.id == evaluation_id)
        .first()
    )

    if not evaluation:
        raise HTTPException(
            status_code=404,
            detail="Ã‰valuation introuvable.",
        )

    updates = data.model_dump(exclude_unset=True)

    final_value = updates.get(
        "value",
        evaluation.value,
    )
    final_code = updates.get(
        "code",
        evaluation.code,
    )

    if "value" in updates and updates["value"] is not None:
        final_code = None

    if "code" in updates and updates["code"] is not None:
        final_value = None
        final_code = updates["code"].upper()

    if (final_value is None) == (final_code is None):
        raise HTTPException(
            status_code=400,
            detail="Une Ã©valuation doit contenir value ou code.",
        )

    rule = get_class_rule(
        db,
        evaluation.classe_id,
        final_value,
        final_code,
    )

    if rule is None:
        raise HTTPException(
            status_code=400,
            detail="Aucune rÃ¨gle ne correspond Ã  cette Ã©valuation.",
        )

    evaluation.value = final_value
    evaluation.code = final_code
    evaluation.appreciation = rule.appreciation
    evaluation.rule_id = rule.id

    if "commentaire" in updates:
        evaluation.commentaire = updates["commentaire"]

    if "is_active" in updates:
        evaluation.is_active = updates["is_active"]

    db.commit()
    db.refresh(evaluation)

    evaluation = (
        db.query(StudentEvaluation)
        .options(
            joinedload(StudentEvaluation.student),
            joinedload(StudentEvaluation.classe),
            joinedload(StudentEvaluation.subject),
        )
        .filter(StudentEvaluation.id == evaluation_id)
        .first()
    )

    return evaluation_response_data(evaluation)

@app.delete("/api/student-evaluations/{evaluation_id}")
def delete_student_evaluation(
    evaluation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    evaluation = (
        db.query(StudentEvaluation)
        .filter(StudentEvaluation.id == evaluation_id)
        .first()
    )

    if not evaluation:
        raise HTTPException(
            status_code=404,
            detail="Ã‰valuation introuvable.",
        )

    evaluation.is_active = False
    db.commit()

    return {"message": "Ã‰valuation dÃ©sactivÃ©e avec succÃ¨s."}

@app.get(
    "/api/students/{student_id}/bulletin",
    response_model=BulletinResponse,
)
def get_student_bulletin(
    student_id: int,
    school_year_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    student = (
        db.query(Student)
        .options(joinedload(Student.classe))
        .filter(Student.id == student_id)
        .first()
    )

    if not student:
        raise HTTPException(
            status_code=404,
            detail="Ã‰lÃ¨ve introuvable.",
        )

    if school_year_id is None:
        school_year = (
            db.query(SchoolYear)
            .filter(SchoolYear.is_active.is_(True))
            .order_by(SchoolYear.date_debut.desc())
            .first()
        )
    else:
        school_year = (
            db.query(SchoolYear)
            .filter(SchoolYear.id == school_year_id)
            .first()
        )

    if not school_year:
        raise HTTPException(
            status_code=404,
            detail="AnnÃ©e scolaire introuvable.",
        )

    classe_nom = (
        student.classe.nom
        if student.classe
        else "Non affectÃ©"
    )

    evaluations = (
        db.query(StudentEvaluation)
        .filter(
            StudentEvaluation.student_id == student_id,
            StudentEvaluation.school_year_id == school_year.id,
            StudentEvaluation.is_active.is_(True),
        )
        .order_by(
            StudentEvaluation.bimestre.asc(),
            StudentEvaluation.subject_id.asc(),
        )
        .all()
    )

    grouped = {}

    for item in evaluations:
        grouped.setdefault(item.bimestre, []).append(
            evaluation_response_data(item)
        )

    # Moyennes de periode (MPB) calculees depuis les notes
    # MPBn = somme(note_sur_20 x coefficient) / somme(coefficient)
    moyennes_periode = {}
    for number in range(1, 6):
        notes_b = (
            db.query(Note)
            .filter(
                Note.student_id == student_id,
                Note.bimestre == f"Bimestre {number}",
            )
            .all()
        )
        total_general = 0.0
        total_coef = 0.0
        for n in notes_b:
            try:
                note_val = (
                    float(n.note_sur_20)
                    if n.note_sur_20 is not None
                    else None
                )
                coef_val = (
                    float(n.coefficient)
                    if n.coefficient is not None
                    else None
                )
            except (TypeError, ValueError):
                continue
            if note_val is None or coef_val is None:
                continue
            total_general += note_val * coef_val
            total_coef += coef_val
        if total_coef > 0:
            moyennes_periode[number] = round(
                total_general / total_coef, 2
            )

    bimestres = [
        {
            "bimestre": number,
            "evaluations": grouped[number],
            "moyenne_generale": moyennes_periode.get(number),
            "appreciation_generale": None,
        }
        for number in sorted(grouped)
    ]

    # Moyenne annuelle : MAB5 = (MPB1+MPB2+MPB3+MPB4+MPB5)/5
    moyenne_annuelle = None
    if len(moyennes_periode) == 5:
        moyenne_annuelle = round(
            sum(moyennes_periode[n] for n in range(1, 6)) / 5,
            2,
        )

    print("DEBUG MAB5 - moyennes_periode:", moyennes_periode)
    # CODE ELEVE V1 : code de l'inscription de l'annÃ©e
    inscription = (
        db.query(Inscription)
        .filter(
            Inscription.student_id == student.id,
            Inscription.school_year_id == school_year.id,
        )
        .first()
    )
    code_bulletin = (
        inscription.code if inscription else student.code
    )

    return {
        "student_id": student.id,
        "student_nom": student.nom,
        "code": code_bulletin,
        "student_prenom": student.prenom,
        "student_matricule": student.matricule,
        "classe_nom": classe_nom,
        "school_year_libelle": school_year.libelle,
        "bimestres": bimestres,
        "moyenne_annuelle": moyenne_annuelle,
        "appreciation_annuelle": None,
        "rang_classe": None,
        "effectif_classe": None,
    }

# ============================================================
# PAIEMENTS
# ============================================================

@app.get("/api/payments")
def get_payments(
    student_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Payment)

    if student_id is not None:
        query = query.filter(
            Payment.student_id == student_id
        )

    return query.order_by(
        Payment.payment_date.desc(),
        Payment.id.desc(),
    ).all()

@app.get("/api/payments/{payment_id}")
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = (
        db.query(Payment)
        .filter(Payment.id == payment_id)
        .first()
    )

    if not payment:
        raise HTTPException(
            status_code=404,
            detail="Paiement introuvable.",
        )

    return payment

# ============================================================
# NOTES - NOUVEL ENDPOINT
# ============================================================

@app.post("/api/notes")
def save_notes(payload: dict, db: Session = Depends(get_db)):
    """Sauvegarde les notes d'un Ã©lÃ¨ve"""
    from models.note import Note

    notes = payload.get("notes", [])

    saved_count = 0
    for note_data in notes:
        note = Note(
            student_id=note_data.get("student_id"),
            matiere=note_data.get("matiere"),
            niveau_competence=note_data.get("niveau_competence", "â€”"),
            note_sur_10=note_data.get("note_sur_10", "â€”"),
            note_sur_7=note_data.get("note_sur_7", "â€”"),
            note_sur_5=note_data.get("note_sur_5", "â€”"),
            semestre=note_data.get("semestre", "1"),
            palier=note_data.get("palier", "Primaire")
        )
        db.add(note)
        saved_count += 1

    db.commit()
    return {"message": f"{saved_count} notes sauvegardÃ©es", "count": saved_count}

# ============================================================
# FIN
# ============================================================



class EvaluationPonctualiteCreate(BaseModel):
    matricule: str
    nom_prenom: str = ""
    fonction: str = ""
    salaire_base: float = 0
    date: Optional[str] = None
    retenu_minute_heure: float = 0
    retenu_absence: float = 0
    retenu_retard: float = 0
    salaire_net: float = 0
    cumulation_totale: float = 0
    heure_entree_lundi: str = ""
    heure_sortie_lundi: str = ""
    minutes_lundi: float = 0
    heure_entree_mardi: str = ""
    heure_sortie_mardi: str = ""
    minutes_mardi: float = 0
    heure_entree_mercredi: str = ""
    heure_sortie_mercredi: str = ""
    minutes_mercredi: float = 0
    heure_entree_jeudi: str = ""
    heure_sortie_jeudi: str = ""
    minutes_jeudi: float = 0
    heure_entree_vendredi: str = ""
    heure_sortie_vendredi: str = ""
    minutes_vendredi: float = 0


class AbsenceJustifieeUpdate(BaseModel):
    absence_justifiee: bool


@app.get(
    "/api/zkteco-pointages"
)
def lire_pointages_zkteco(
    matricule: str,
    date: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        d = datetime.strptime(
            date, "%Y-%m-%d"
        )
    except Exception:
        return {
            "entree": "",
            "sortie": "",
            "demi_journee": False,
        }
    debut = datetime(
        d.year, d.month, d.day, 0, 0, 0
    )
    fin = debut + timedelta(days=1)
    punches = (
        db.query(
            ZktecoPointage
        )
        .filter(
            ZktecoPointage.matricule == matricule,
            ZktecoPointage.date_pointage >= debut,
            ZktecoPointage.date_pointage < fin,
        )
        .order_by(
            ZktecoPointage.heure
        )
        .all()
    )
    if not punches:
        return {
            "entree": "",
            "sortie": "",
            "demi_journee": False,
        }
    entree = punches[0].heure.strftime(
        "%H:%M"
    )
    sortie = punches[-1].heure.strftime(
        "%H:%M"
    )
    return {
        "entree": entree,
        "sortie": sortie,
        "demi_journee": len(punches) == 1,
    }


@app.post(
    "/api/sync-zkteco"
)
def synchroniser_zkteco(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import shutil
    import pyodbc
    import sqlite3
    from pathlib import Path
    from datetime import datetime
    mdb = Path(
        r"C:\Program Files (x86)\ZKTeco\ZKTeco\att2000.mdb"
    )
    copie = Path(
        r"C:\Projets\enoumeco\server\zkteco_copy.mdb"
    )
    chaine = (
        "DRIVER={Microsoft Access Driver"
        " (*.mdb, *.accdb)};DBQ="
        + str(mdb) + ";"
    )
    try:
        conn = pyodbc.connect(
            chaine
        )
    except Exception:
        try:
            shutil.copyfile(
                mdb, copie
            )
        except Exception as e:
            return {
                "erreur": str(e)
            }
        chaine = (
            "DRIVER={Microsoft Access Driver"
            " (*.mdb, *.accdb)};DBQ="
            + str(copie) + ";"
        )
        try:
            conn = pyodbc.connect(
                chaine
            )
        except Exception as e:
            return {
                "erreur": str(e)
            }
    cur = conn.cursor()
    cur.execute(
        "SELECT USERID, Badgenumber FROM USERINFO"
    )
    users = {
        u[0]: u[1]
        for u in cur.fetchall()
    }
    cur.execute(
        "SELECT USERID, CHECKTIME, CHECKTYPE FROM CHECKINOUT"
    )
    pointages = cur.fetchall()
    conn.close()
    chemin_db = str(
        Path.cwd() / "enoumeco.db"
    )
    conn2 = sqlite3.connect(
        chemin_db,
        timeout=30,
    )
    cur2 = conn2.cursor()
    cur2.execute(
        "PRAGMA journal_mode=WAL"
    )
    cur2.execute(
        "PRAGMA busy_timeout=30000"
    )
    cur2.execute(
        "CREATE TABLE IF NOT EXISTS"
        " zkteco_pointages ("
        " id INTEGER PRIMARY KEY"
        " AUTOINCREMENT,"
        " matricule TEXT NOT NULL,"
        " date_pointage TEXT NOT NULL,"
        " heure TEXT NOT NULL,"
        " type_pointage TEXT,"
        " UNIQUE(matricule, heure))"
    )
    conn2.commit()
    try:
        cur2.execute(
            "ALTER TABLE"
            " retentions_ponctualites"
            " ADD COLUMN journee"
            " TEXT DEFAULT"
            " 'Une seule'"
        )
        conn2.commit()
    except Exception:
        conn2.rollback()
    importes = 0
    for p in pointages:
        userid, checktime, checktype = p
        badge = users.get(
            userid
        )
        if not badge:
            continue
        date_str = (
            checktime.strftime(
                "%Y-%m-%d"
            )
        )
        heure_str = (
            checktime.strftime(
                "%H:%M:%S"
            )
        )
        cur2.execute(
            "INSERT OR IGNORE INTO"
            " zkteco_pointages"
            " (matricule,"
            " date_pointage, heure,"
            " type_pointage)"
            " VALUES (?, ?, ?, ?)",
            (
                badge, date_str,
                heure_str,
                checktype,
            ),
        )
        if cur2.rowcount > 0:
            importes += 1
    conn2.commit()
    jours = [
        "lundi", "mardi",
        "mercredi", "jeudi",
        "vendredi",
    ]
    cur2.execute(
        "SELECT matricule, nom_prenom, fonction,"
        " salaire_base,"
        " retenu_minute_heure"
        " FROM retentions_ponctualites"
    )
    retentions = {
        r[0]: r
        for r in cur2.fetchall()
    }
    cur2.execute(
        "SELECT matricule, date"
        " FROM evaluations_ponctualites"
    )
    evals = {
        e[0]: e[1]
        for e in cur2.fetchall()
    }
    crees = 0
    mis_a_jour = 0
    for badge, retenue in sorted(
        retentions.items()
    ):
        if badge not in evals:
            cur2.execute(
                "INSERT INTO"
                " evaluations_ponctualites"
                " (matricule, nom_prenom,"
                " fonction, salaire_base,"
                " retenu_minute_heure)"
                " VALUES (?, ?, ?, ?, ?)",
                (
                    badge,
                    retenue[1] or "",
                    retenue[2] or "",
                    retenue[3] or 0,
                    retenue[4] or 0,
                ),
            )
            crees += 1
        date_eval = None
        cur2.execute(
            "SELECT date FROM"
            " evaluations_ponctualites"
            " WHERE matricule = ?",
            (badge,),
        )
        r = cur2.fetchone()
        if r and r[0]:
            date_eval = r[0][:10]
        if not date_eval:
            continue
        cur2.execute(
            "SELECT MIN(heure),"
            " MAX(heure)"
            " FROM zkteco_pointages"
            " WHERE matricule = ?"
            " AND date_pointage = ?",
            (badge, date_eval),
        )
        r2 = cur2.fetchone()
        if not r2 or not r2[0]:
            continue
        entree = r2[0][:5]
        sortie = r2[1][:5]
        d = datetime.strptime(
            date_eval, "%Y-%m-%d"
        )
        if d.weekday() > 4:
            continue
        jour = jours[d.weekday()]
        h1 = entree.split(":")
        h2 = sortie.split(":")
        minutes = (
            int(h2[0]) * 60
            + int(h2[1])
            - int(h1[0]) * 60
            - int(h1[1])
        )
        if minutes < 0:
            minutes = 0
        cur2.execute(
            "UPDATE"
            " evaluations_ponctualites"
            " SET heure_entree_"
            + jour + " = ?,"
            " heure_sortie_"
            + jour + " = ?,"
            " minutes_" + jour
            + " = ?"
            " WHERE matricule = ?",
            (
                entree, sortie,
                minutes, badge,
            ),
        )
        mis_a_jour += 1
    conn2.commit()
    conn2.close()
    return {
        "pointages_importes": importes,
        "evaluations_creees": crees,
        "evaluations_mises_a_jour": mis_a_jour,
    }


@app.get(
    "/api/evaluations-ponctualites"
)
def lister_evaluations_ponctualites(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
    date: str = None,
    matricule: str = None,
):
    requete = db.query(
        EvaluationPonctualite
    )
    requete = requete.filter(
        EvaluationPonctualite
        .est_supprime
        .isnot(1)
    )
    if date:
        requete = requete.filter(
            EvaluationPonctualite.date.like(
                date + "%"
            )
        )
    if matricule:
        requete = requete.filter(
            EvaluationPonctualite.matricule
            == matricule
        )
    evals = (
        requete.order_by(
            EvaluationPonctualite.id
        )
        .all()
    )
    resultat = []
    for e in evals:
        retenue = (
            db.query(RetentionPonctualite)
            .filter(
                RetentionPonctualite.matricule
                == e.matricule
            )
            .first()
        )
        try:
            heures_retenu = float(
                retenue.nombre_heures or 0
            ) if retenue else 0.0
        except (TypeError, ValueError):
            heures_retenu = 0.0
        try:
            salaire_retenu = float(
                e.salaire_base or 0
            )
        except (TypeError, ValueError):
            salaire_retenu = 0.0
        if heures_retenu > 0:
            retenu_minute = (
                salaire_retenu
                / (heures_retenu * 60 * 20)
            )
        else:
            retenu_minute = (
                e.retenu_minute_heure or 0
            )
        try:
            cumulation_affiche = float(
                e.cumulation_totale or 0
            )
        except (TypeError, ValueError):
            cumulation_affiche = 0.0
        retenu_retard_affiche = (
            cumulation_affiche
            * float(retenu_minute or 0)
        )

        d = {
            "id": e.id,
            "matricule": e.matricule,
            "nom_prenom": e.nom_prenom or "",
            "fonction": e.fonction or "",
            "salaire_base": e.salaire_base or 0,
            "date": (
                e.date.strftime(
                    "%Y-%m-%d"
                )
                if e.date
                else ""
            ),
            "retenu_minute_heure": retenu_minute,
            "retenu_absence": e.retenu_absence or 0,
        "absence_justifiee": bool(e.absence_justifiee or False),
            "retenu_retard": retenu_retard_affiche,
            "salaire_net": e.salaire_net or 0,
            "cumulation_totale": e.cumulation_totale or 0,
        }
        for j in (
            "lundi", "mardi",
            "mercredi", "jeudi",
            "vendredi",
        ):
            d["heure_entree_"
                + j] = (
                getattr(
                    e,
                    "heure_entree_"
                    + j,
                )
                or ""
            )
            d["heure_sortie_"
                + j] = (
                getattr(
                    e,
                    "heure_sortie_"
                    + j,
                )
                or ""
            )
            d["minutes_"
                + j] = (
                getattr(
                    e,
                    "minutes_"
                    + j,
                )
                or 0
            )
        resultat.append(d)
    return resultat


@app.post(
    "/api/evaluations-ponctualites"
)
def creer_evaluation_ponctualite(
    donnees: EvaluationPonctualiteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    e = EvaluationPonctualite(
        matricule=donnees.matricule,
        nom_prenom=(
            donnees.nom_prenom
            or None
        ),
        fonction=(
            donnees.fonction
            or None
        ),
        salaire_base=(
            donnees.salaire_base
        ),
        date=(
            datetime.strptime(
                donnees.date,
                "%Y-%m-%d",
            ).date()
            if donnees.date
            else None
        ),
        retenu_minute_heure=(
            donnees.retenu_minute_heure
        ),
        retenu_absence=(
            donnees.retenu_absence
        ),
        retenu_retard=(
            donnees.retenu_retard
        ),
        salaire_net=(
            donnees.salaire_net
        ),
        cumulation_totale=(
            donnees.cumulation_totale
        ),
    )
    for j in (
        "lundi", "mardi",
        "mercredi", "jeudi",
        "vendredi",
    ):
        setattr(
            e,
            "heure_entree_" + j,
            getattr(
                donnees,
                "heure_entree_" + j,
            ) or None,
        )
        setattr(
            e,
            "heure_sortie_" + j,
            getattr(
                donnees,
                "heure_sortie_" + j,
            ) or None,
        )
        setattr(
            e,
            "minutes_" + j,
            getattr(
                donnees,
                "minutes_" + j,
            ) or 0,
        )
    db.add(e)
    db.commit()
    db.refresh(e)
    return {
        "id": e.id,
        "message": "Evaluation enregistree.",
    }


@app.patch(
    "/api/evaluations-ponctualites/"
    "{evaluation_id}/absence-justifiee"
)
def definir_absence_justifiee(
    evaluation_id: int,
    donnees: AbsenceJustifieeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    e = (
        db.query(EvaluationPonctualite)
        .filter(
            EvaluationPonctualite.id
            == evaluation_id
        )
        .first()
    )
    if not e:
        from fastapi import HTTPException
        raise HTTPException(
            status_code=404,
            detail="Evaluation introuvable",
        )
    e.absence_justifiee = (
        donnees.absence_justifiee
    )
    if donnees.absence_justifiee:
        e.retenu_absence = 0
    db.commit()
    db.refresh(e)
    return {
        "id": e.id,
        "absence_justifiee": bool(
            e.absence_justifiee
        ),
        "retenu_absence": (
            e.retenu_absence or 0
        ),
    }


@app.put(
    "/api/evaluations-ponctualites/"
    "{evaluation_id}"
)
def modifier_evaluation_ponctualite(
    evaluation_id: int,
    donnees: EvaluationPonctualiteCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    e = (
        db.query(EvaluationPonctualite)
        .filter(
            EvaluationPonctualite.id
            == evaluation_id
        )
        .first()
    )
    if not e:
        from fastapi import (
            HTTPException,
        )

        raise HTTPException(
            status_code=404,
            detail="Evaluation"
            " introuvable.",
        )
    e.matricule = donnees.matricule
    e.nom_prenom = (
        donnees.nom_prenom or None
    )
    e.fonction = (
        donnees.fonction or None
    )
    e.salaire_base = (
        donnees.salaire_base
    )
    e.date = (
        datetime.strptime(
            donnees.date,
            "%Y-%m-%d",
        ).date()
        if donnees.date
        else None
    )
    e.retenu_minute_heure = (
        donnees.retenu_minute_heure
    )
    e.retenu_absence = (
        donnees.retenu_absence
    )
    e.retenu_retard = (
        donnees.retenu_retard
    )
    e.salaire_net = (
        donnees.salaire_net
    )
    for j in (
        "lundi", "mardi",
        "mercredi", "jeudi",
        "vendredi",
    ):
        setattr(
            e,
            "heure_entree_" + j,
            getattr(
                donnees,
                "heure_entree_" + j,
            ) or None,
        )
        setattr(
            e,
            "heure_sortie_" + j,
            getattr(
                donnees,
                "heure_sortie_" + j,
            ) or None,
        )
        setattr(
            e,
            "minutes_" + j,
            getattr(
                donnees,
                "minutes_" + j,
            ) or 0,
        )
    db.commit()
    db.refresh(e)
    return {
        "id": e.id,
        "message": "Evaluation modifiee.",
    }


@app.delete(
    "/api/evaluations-ponctualites/"
    "{evaluation_id}"
)
def supprimer_evaluation_ponctualite(
    evaluation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    e = (
        db.query(EvaluationPonctualite)
        .filter(
            EvaluationPonctualite.id
            == evaluation_id
        )
        .first()
    )
    if not e:
        from fastapi import (
            HTTPException,
        )

        raise HTTPException(
            status_code=404,
            detail="Evaluation"
            " introuvable.",
        )
    e.est_supprime = 1
    db.commit()
    return {
        "message": "Evaluation supprimee.",
    }




@app.put(
    "/api/classes-settings/{class_id}",
    response_model=ClassroomResponse,
)
def update_class_settings(
    class_id: int,
    data: ClassroomUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Modifier une classe."""
    db_class = db.query(Classroom).filter(Classroom.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=404, detail="Classe non trouvÃ©e")

    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_class, key, value)

    db.commit()
    db.refresh(db_class)
    return db_class

@app.delete(
    "/api/classes-settings/{class_id}",
    status_code=204,
)
def delete_class_settings(
    class_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Supprimer une classe."""
    db_class = db.query(Classroom).filter(Classroom.id == class_id).first()
    if not db_class:
        raise HTTPException(status_code=404, detail="Classe non trouvÃ©e")

    db.delete(db_class)
    db.commit()
    return None

@app.post(
    "/api/school-years",
    response_model=SchoolYearResponse,
    status_code=201,
)
def create_school_year_alias(
    data: SchoolYearCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return create_school_year(data, db, current_user)

@app.put(
    "/api/school-years/{year_id}",
    response_model=SchoolYearResponse,
)
def update_school_year_alias(
    year_id: int,
    data: SchoolYearUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return update_school_year_settings(year_id, data, db, current_user)

# ============================================================
# NOTES PAR BIMESTRE (bulletin)
# ============================================================

@app.get("/api/students/{student_id}/notes")
def get_student_notes(
    student_id: int,
    bimestre: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    school_year_id: int = Query(None),
):
    q = db.query(Note).filter(
        Note.student_id == student_id,
        Note.bimestre == bimestre,
    )
    if isinstance(school_year_id, int):
        q = q.filter(Note.school_year_id == school_year_id)
    return q.all()

@app.post("/api/students/{student_id}/notes")
def save_student_notes(
    student_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bimestre = data.get("bimestre", "")
    notes = data.get("notes", [])

    if not bimestre:
        raise HTTPException(status_code=400, detail="Bimestre manquant.")

    for n in notes:
        _v = n.get("note")
        if _v is None or str(_v).strip() == "":
            continue
        try:
            _depasse = float(str(_v).replace(",", ".")) > 10
        except (TypeError, ValueError):
            continue
        if _depasse:
            raise HTTPException(
                status_code=400,
                detail="La note ne peut pas être supérieure à 10",
            )

    noms_recus = [
        str(n.get("matiere", "")) for n in notes if n.get("matiere")
    ]
    if noms_recus:
        db.query(Note).filter(
            Note.student_id == student_id,
            Note.bimestre == bimestre,
            Note.matiere.in_(noms_recus),
        ).delete(synchronize_session=False)

    from sqlalchemy import text as _sql_text
    annee_id = db.execute(
        _sql_text("SELECT school_year_id FROM students WHERE id = :i"),
        {"i": student_id},
    ).scalar()

    for n in notes:
        note_val = n.get("note")
        niveau_val = n.get("niveau_developpement")

        # Maternelle : niveau seul (A/B/C/E) sans note sur 20
        if note_val is None and not niveau_val:
            continue

        db.add(Note(
            student_id=student_id,
            matiere=n.get("matiere", ""),
            note_sur_20=str(note_val) if note_val is not None else None,
            coefficient=str(n.get("coefficient")) if n.get("coefficient") is not None else None,
            niveau_developpement=niveau_val or None,
            bimestre=bimestre,
            school_year_id=annee_id,
        ))

    db.commit()
    return {"message": "Notes enregistrÃ©es.", "count": len(notes)}

@app.on_event("startup")
def _ajouter_colonne_coranique_inclus():
    from sqlalchemy import text
    from core.database import engine
    try:
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE students ADD COLUMN "
                "coranique_inclus BOOLEAN DEFAULT 0"
            ))
            conn.commit()
            print("Colonne coranique_inclus ajoutee a students.")
        try:
            with engine.begin() as conn:
                conn.execute(text(
                    "ALTER TABLE produits ADD COLUMN quantite_initiale INTEGER"
                ))
        except Exception:
            pass
    except Exception:
        pass  # colonne deja presente


@app.on_event("startup")
def _ajouter_colonnes_garderie():
    from sqlalchemy import text
    from core.database import engine
    try:
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE students ADD COLUMN "
                "garderie INTEGER DEFAULT 0"
            ))
            conn.commit()
            print("Colonne garderie ajoutee a students.")
    except Exception:
        pass
    try:
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE students ADD COLUMN "
                "garderie_inclus BOOLEAN DEFAULT 0"
            ))
            conn.commit()
            print("Colonne garderie_inclus ajoutee a students.")
    except Exception:
        pass


@app.on_event("startup")
def _ajouter_colonne_niveau_developpement():
    from sqlalchemy import text
    from core.database import engine
    try:
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE notes ADD COLUMN niveau_developpement VARCHAR"
            ))
            conn.commit()
            print("Colonne niveau_developpement ajoutee a la table notes.")
    except Exception:
        pass  # colonne deja presente


@app.on_event("startup")
def _creer_tables_enseignants():
    from sqlalchemy import text
    from core.database import engine

    try:
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE students ADD COLUMN "
                "mode_paiement VARCHAR(20)"
            ))
            conn.commit()
    except Exception:
        pass

    # CODE ELEVE V1 : colonne code + historique
    try:
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE students ADD COLUMN "
                "code VARCHAR(7)"
            ))
            conn.commit()
    except Exception:
        pass

    try:
        # CrÃ©er la table inscriptions avant la migration
        Inscription.__table__.create(
            bind=engine, checkfirst=True
        )

        from sqlalchemy.orm import Session
        db = Session(bind=engine)
        eleves = db.query(Student).all()
        for eleve in eleves:
            if not eleve.code:
                while True:
                    candidat = "".join(
                        str(random.randint(0, 9))
                        for _ in range(7)
                    )
                    existe = db.query(Student).filter(
                        Student.code == candidat
                    ).first()
                    if not existe:
                        break
                eleve.code = candidat
                db.add(Inscription(
                    student_id=eleve.id,
                    code=candidat,
                    classe_id=eleve.classe_id,
                    school_year_id=eleve.school_year_id,
                ))
        db.commit()
        db.close()
    except Exception as erreur:
        pass

    from core.database import engine as _engine, Base as _Base
    import models.teacher  # noqa: F401
    _Base.metadata.create_all(bind=_engine)
try:
    from sqlalchemy import text as _text_abs
    with _engine.connect() as _conn_abs:
        _conn_abs.execute(_text_abs(
            "ALTER TABLE evaluations_ponctualites"
            " ADD COLUMN absence_justifiee"
            " BOOLEAN DEFAULT 0"
        ))
        _conn_abs.commit()
except Exception:
    pass

# ============================================================
# Ã‰COLAGE
# ============================================================

from pydantic import BaseModel
from typing import Optional as _Optional

try:
    from models.evaluation import (
        EcolageRule, StudentPayment,
    )
except ImportError:
    from .models.evaluation import (
        EcolageRule, StudentPayment,
    )

class EcolageRuleCreate(BaseModel):
    classe_id: int
    mode_paiement: str
    montant: float

class EcolageRuleUpdate(BaseModel):
    classe_id: _Optional[int] = None
    mode_paiement: _Optional[str] = None
    montant: _Optional[float] = None

def _ecolage_valide(data) -> str:
    mode = str(data.mode_paiement or "").strip()
    if mode not in ("Normal", "Boursier", "Avancement", "Régularisation"):
        raise HTTPException(
            status_code=400,
            detail="Le mode de paiement doit Ãªtre "
            "'Normal' ou 'Boursier'.",
        )
    if data.montant is None or data.montant < 0:
        raise HTTPException(
            status_code=400,
            detail="Le montant doit Ãªtre positif.",
        )
    return mode

def _ecolage_existe(db: Session, rule_id: int) -> EcolageRule:
    rule = (
        db.query(EcolageRule)
        .filter(EcolageRule.id == rule_id)
        .first()
    )
    if not rule:
        raise HTTPException(
            status_code=404,
            detail="RÃ¨gle d'Ã©colage introuvable.",
        )
    return rule

@app.get("/api/ecolage/rules")
def get_ecolage_rules(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    EcolageRule.__table__.create(
        bind=db.get_bind(), checkfirst=True
    )
    rules = (
        db.query(EcolageRule)
        .order_by(EcolageRule.classe_id.asc(), EcolageRule.id.asc())
        .all()
    )
    return [
        {
            "id": rule.id,
            "classe_id": rule.classe_id,
            "mode_paiement": rule.mode_paiement,
            "montant": rule.montant,
        }
        for rule in rules
    ]

@app.post("/api/ecolage/rules", status_code=201)
def create_ecolage_rule(
    data: EcolageRuleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    EcolageRule.__table__.create(
        bind=db.get_bind(), checkfirst=True
    )
    mode = _ecolage_valide(data)

    classe = (
        db.query(Classroom)
        .filter(Classroom.id == data.classe_id)
        .first()
    )
    if not classe:
        raise HTTPException(
            status_code=404, detail="Classe introuvable."
        )

    rule = EcolageRule(
        classe_id=data.classe_id,
        mode_paiement=mode,
        montant=data.montant,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)

    return {
        "id": rule.id,
        "classe_id": rule.classe_id,
        "mode_paiement": rule.mode_paiement,
        "montant": rule.montant,
    }

@app.put("/api/ecolage/rules/{rule_id}")
def update_ecolage_rule(
    rule_id: int,
    data: EcolageRuleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = _ecolage_existe(db, rule_id)

    if data.classe_id is not None:
        classe = (
            db.query(Classroom)
            .filter(Classroom.id == data.classe_id)
            .first()
        )
        if not classe:
            raise HTTPException(
                status_code=404, detail="Classe introuvable."
            )
        rule.classe_id = data.classe_id

    if data.mode_paiement is not None:
        rule.mode_paiement = _ecolage_valide(
            type("D", (), {
                "mode_paiement": data.mode_paiement,
                "montant": data.montant
                if data.montant is not None
                else rule.montant,
            })()
        )

    if data.montant is not None:
        if data.montant < 0:
            raise HTTPException(
                status_code=400,
                detail="Le montant doit Ãªtre positif.",
            )
        rule.montant = data.montant

    db.commit()
    db.refresh(rule)

    return {
        "id": rule.id,
        "classe_id": rule.classe_id,
        "mode_paiement": rule.mode_paiement,
        "montant": rule.montant,
    }

@app.delete("/api/ecolage/rules/{rule_id}")
def delete_ecolage_rule(
    rule_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rule = _ecolage_existe(db, rule_id)
    db.delete(rule)
    db.commit()
    return {"message": "RÃ¨gle d'Ã©colage supprimÃ©e avec succÃ¨s."}

# ============================================================
# PAIEMENTS DES Ã‰LÃˆVES
# ============================================================

class StudentPaymentCreate(BaseModel):
    student_id: int
    school_year_id: int
    classe_id: int
    mois: list[str]
    montant: float
    mode_paiement: str
    dates_paiement: _Optional[dict] = None
    remise: float = 0.0
    regularisation: float = 0.0

def _student_payment_existe(db: Session, rule_id: int):
    return (
        db.query(StudentPayment)
        .filter(StudentPayment.id == rule_id)
        .first()
    )

@app.get("/api/student-payments")
def get_student_payments(
    student_id: Optional[int] = None,
    school_year_id: Optional[int] = None,
    mois: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    StudentPayment.__table__.create(
        bind=db.get_bind(), checkfirst=True
    )
    from sqlalchemy import text
    try:
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN date_paiement VARCHAR(10)"
        ))
        db.commit()
    except Exception:
        db.rollback()
    try:
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN remise FLOAT DEFAULT 0"
        ))
        db.commit()
    except Exception:
        db.rollback()
    try:
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN regularisation FLOAT DEFAULT 0"
        ))
        db.commit()
    except Exception:
        db.rollback()
    query = db.query(StudentPayment)
    if student_id is not None:
        query = query.filter(
            StudentPayment.student_id == student_id
        )
    if school_year_id is not None:
        query = query.filter(
            StudentPayment.school_year_id == school_year_id
        )
    if mois is not None:
        query = query.filter(
            StudentPayment.mois == mois
        )
    paiements = query.all()
    return [
        {
            "id": p.id,
            "student_id": p.student_id,
            "school_year_id": p.school_year_id,
            "classe_id": p.classe_id,
            "mois": p.mois,
            "montant": p.montant,
            "mode_paiement": p.mode_paiement,
            "date_paiement": p.date_paiement,
            "remise": p.remise,
            "regularisation": p.regularisation,
        }
        for p in paiements
    ]

@app.post("/api/student-payments")
def create_student_payments(
    data: StudentPaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    StudentPayment.__table__.create(
        bind=db.get_bind(), checkfirst=True
    )
    from sqlalchemy import text
    try:
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN date_paiement VARCHAR(10)"
        ))
        db.commit()
    except Exception:
        db.rollback()
    try:
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN remise FLOAT DEFAULT 0"
        ))
        db.commit()
    except Exception:
        db.rollback()
    try:
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN regularisation FLOAT DEFAULT 0"
        ))
        db.commit()
    except Exception:
        db.rollback()
    mode = str(data.mode_paiement or "").strip()
    if mode not in ("Normal", "Boursier", "Avancement", "Régularisation"):
        raise HTTPException(
            status_code=400,
            detail="Mode de paiement invalide.",
        )
    crees = 0
    for mois in data.mois:
        existant = (
            db.query(StudentPayment)
            .filter(
                StudentPayment.student_id == data.student_id,
                StudentPayment.school_year_id
                == data.school_year_id,
                func.lower(StudentPayment.mois) == func.lower(mois),
                StudentPayment.mode_paiement == mode,
            )
            .first()
        )
        if existant:
            existant.remise = data.remise or 0
            existant.montant = data.montant
            existant.regularisation = data.regularisation or 0
            if data.dates_paiement and data.dates_paiement.get(mois):
                existant.date_paiement = data.dates_paiement.get(mois)
            crees += 1
            continue
        db.add(
            StudentPayment(
                student_id=data.student_id,
                school_year_id=data.school_year_id,
                classe_id=data.classe_id,
                mois=mois,
                montant=data.montant,
                mode_paiement=mode,
                date_paiement=(
                    (data.dates_paiement or {}).get(mois)
                ),
                remise=data.remise,
                regularisation=data.regularisation or 0,
            )
        )
        crees += 1
    db.commit()
    return {"message": f"{crees} mois enregistrÃ©(s).", "crees": crees}

@app.get("/api/recouvrement/recalls")
def recouvrement_recalls(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from sqlalchemy import text
    try:
        db.execute(text(
            "CREATE TABLE IF NOT EXISTS recouvrement_rappels ("
            "id SERIAL PRIMARY KEY, "
            "student_id INTEGER NOT NULL, "
            "school_year_id INTEGER NOT NULL, "
            "nb_mois_recouverts INTEGER DEFAULT 0, "
            "rendez_vous VARCHAR(10), "
            "observation TEXT, "
            "created_at TIMESTAMP DEFAULT NOW())"
        ))
        db.commit()
    except Exception:
        db.rollback()
    rows = db.execute(text(
        "SELECT id, student_id, school_year_id, "
        "nb_mois_recouverts, rendez_vous, observation "
        "FROM recouvrement_rappels ORDER BY id"
    )).fetchall()
    return [
        {
            "id": r[0], "student_id": r[1],
            "school_year_id": r[2],
            "nb_mois_recouverts": r[3],
            "rendez_vous": r[4], "observation": r[5],
        }
        for r in rows
    ]

@app.post("/api/recouvrement/save-recall")
def recouvrement_save_recall(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from sqlalchemy import text
    try:
        db.execute(text(
            "CREATE TABLE IF NOT EXISTS recouvrement_rappels ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "student_id INTEGER NOT NULL, "
            "school_year_id INTEGER NOT NULL, "
            "nb_mois_recouverts INTEGER DEFAULT 0, "
            "rendez_vous TEXT, "
            "observation TEXT, "
            "created_at TEXT DEFAULT CURRENT_TIMESTAMP)"
        ))
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Creation table impossible : " + str(e),
        )
    sid = data.get("student_id")
    annee = data.get("school_year_id")
    if not sid or not annee:
        raise HTTPException(
            status_code=400,
            detail="student_id et school_year_id requis.",
        )
    try:
        db.execute(text(
            "INSERT INTO recouvrement_rappels "
            "(student_id, school_year_id, nb_mois_recouverts, "
            "rendez_vous, observation) "
            "VALUES (:s, :y, :n, :rv, :o)"
        ), {"s": sid, "y": annee,
            "n": data.get("nb_mois_recouverts") or 0,
            "rv": data.get("rendez_vous"),
            "o": data.get("observation")})
        db.commit()
    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Enregistrement du rappel impossible : "
            + str(e),
        )
    return {"message": "Rappel enregistrÃ©."}

@app.post("/api/recouvrement/mark-paid")
def recouvrement_mark_paid(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from sqlalchemy import text
    try:
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN observation TEXT"
        ))
        db.execute(text(
            "ALTER TABLE student_payments "
            "ADD COLUMN rendez_vous VARCHAR(10)"
        ))
        db.commit()
    except Exception:
        db.rollback()
    sid = data.get("student_id")
    annee = data.get("school_year_id")
    mois = data.get("mois")
    if not sid or not annee or not mois:
        raise HTTPException(
            status_code=400,
            detail="student_id, school_year_id et mois requis.",
        )
    existant = db.query(StudentPayment).filter(
        StudentPayment.student_id == sid,
        StudentPayment.school_year_id == annee,
        func.lower(StudentPayment.mois) == func.lower(mois),
    ).first()
    if existant:
        db.execute(text(
            "UPDATE student_payments SET date_paiement=:d, "
            "observation=:o, rendez_vous=:rv WHERE id=:id"
        ), {"d": data.get("date_paiement"),
            "o": data.get("observation"),
            "rv": data.get("rendez_vous"),
            "id": existant.id})
    else:
        db.execute(text(
            "INSERT INTO student_payments "
            "(student_id, school_year_id, classe_id, mois, "
            "montant, mode_paiement, date_paiement, observation, "
            "rendez_vous) "
            "VALUES (:s, :y, :c, :m, :montant, 'Normal', :d, :o, :rv)"
        ), {"s": sid, "y": annee,
            "c": data.get("classe_id"),
            "m": mois,
            "montant": data.get("montant") or 0,
            "d": data.get("date_paiement"),
            "o": data.get("observation"),
            "rv": data.get("rendez_vous")})
    db.commit()
    return {"message": "Paiement enregistré."}

@app.delete("/api/student-payments")
def delete_student_payment(
    student_id: int,
    school_year_id: int,
    mois: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import unicodedata

    def _norm_mois(x):
        s = str(x or "").strip().lower()
        s = unicodedata.normalize("NFKD", s)
        return "".join(
            c for c in s
            if not unicodedata.combining(c)
        )

    paiements = (
        db.query(StudentPayment)
        .filter(
            StudentPayment.student_id == student_id,
            StudentPayment.school_year_id == school_year_id,
        )
        .all()
    )
    paiement = next(
        (
            p for p in paiements
            if _norm_mois(p.mois) == _norm_mois(mois)
        ),
        None,
    )
    if not paiement:
        raise HTTPException(
            status_code=404, detail="Paiement introuvable."
        )
    db.delete(paiement)
    db.commit()
    return {"message": "Paiement supprimÃ©."}


# ============================================================
# BOUTIQUE SCOLAIRE (Bibliotheque) : stock et ventes
# ============================================================

@app.get("/api/boutique/stock")
def boutique_stock_liste(
    search: str = Query("", description="Recherche produit"),
    school_year_id: Optional[int] = Query(None, gt=0),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(BoutiqueStock)
    if school_year_id:
        q = q.filter(BoutiqueStock.school_year_id == school_year_id)
    if search:
        q = q.filter(BoutiqueStock.produit.ilike(f"%{search}%"))
    stocks = q.order_by(BoutiqueStock.id.desc()).all()

    resultats = []
    for s in stocks:
        vendus = (
            db.query(func.coalesce(func.sum(BoutiqueVente.quantite_vendue), 0))
            .filter(BoutiqueVente.stock_id == s.id)
            .scalar()
        )
        resultats.append({
            "id": s.id,
            "produit": s.produit,
            "quantite": s.quantite,
            "prix_achat": s.prix_achat,
            "montant_total": s.montant_total,
            "school_year_id": s.school_year_id,
            "date_enregistrement": str(s.date_enregistrement),
            "stocks_restants": (s.quantite or 0) - (vendus or 0),
        })
    return resultats


@app.post("/api/boutique/stock")
def boutique_stock_ajout(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stock = BoutiqueStock(
        produit=data.get("produit", ""),
        quantite=int(data.get("quantite", 0)),
        prix_achat=float(data.get("prix_achat") or 0),
        montant_total=float(data.get("montant_total") or 0),
        school_year_id=data.get("school_year_id"),
    )
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return {"id": stock.id, "message": "Article ajoute au stock."}


@app.put("/api/boutique/stock/{stock_id}")
def boutique_stock_modif(
    stock_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stock = db.query(BoutiqueStock).get(stock_id)
    if not stock:
        raise HTTPException(status_code=404, detail="Article introuvable.")
    if "produit" in data:
        stock.produit = data["produit"]
    if "quantite" in data:
        stock.quantite = int(data["quantite"])
    if "school_year_id" in data:
        stock.school_year_id = data["school_year_id"]
    if "prix_achat" in data:
        stock.prix_achat = float(data["prix_achat"] or 0)
    if "montant_total" in data:
        stock.montant_total = float(data["montant_total"] or 0)
    db.commit()
    return {"message": "Article modifie."}


@app.delete("/api/boutique/stock/{stock_id}")
def boutique_stock_suppr(
    stock_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    stock = db.query(BoutiqueStock).get(stock_id)
    if not stock:
        raise HTTPException(status_code=404, detail="Article introuvable.")
    db.delete(stock)
    db.commit()
    return {"message": "Article supprime."}


@app.get("/api/boutique/ventes")
def boutique_ventes_liste(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from models.produit import Produit

    ventes = db.query(BoutiqueVente).order_by(BoutiqueVente.id.desc()).all()
    resultats = []
    for v in ventes:
        # Stocks restants : quantite actuelle du Produit correspondant
        produit = (
            db.query(Produit)
            .filter(Produit.nom == v.produit)
            .first()
        )
        restant = produit.quantite if produit else None
        resultats.append({
            "id": v.id,
            "produit": v.produit,
            "quantite_vendue": v.quantite_vendue,
            "montant": v.montant,
            "date_operation": str(v.date_operation),
            "date_vendue": str(v.date_vendue),
            "utilisateur": v.utilisateur,
            "stocks_restants": restant,
        })
    return resultats


@app.post("/api/boutique/ventes")
def boutique_vente_ajout(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from models.produit import Produit

    produit_id = data.get("produit_id")
    quantite_vendue = int(data.get("quantite_vendue", 0))

    produit = db.query(Produit).get(produit_id) if produit_id else None
    if not produit:
        raise HTTPException(
            status_code=404, detail="Produit introuvable."
        )
    if quantite_vendue > (produit.quantite or 0):
        raise HTTPException(
            status_code=400,
            detail=(
                f"Stock insuffisant : {produit.quantite} disponible(s)."
            ),
        )

    vente = BoutiqueVente(
        produit=produit.nom,
        quantite_vendue=quantite_vendue,
        montant=float(data.get("montant", 0)),
        utilisateur=data.get("utilisateur", ""),
    )
    produit.quantite = (produit.quantite or 0) - quantite_vendue
    db.add(vente)
    db.commit()
    db.refresh(vente)
    return {"id": vente.id, "message": "Vente enregistree."}


@app.put("/api/boutique/ventes/{vente_id}")
def boutique_vente_modif(
    vente_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    vente = db.query(BoutiqueVente).get(vente_id)
    if not vente:
        raise HTTPException(status_code=404, detail="Vente introuvable.")
    if "quantite_vendue" in data:
        vente.quantite_vendue = int(data["quantite_vendue"])
    if "montant" in data:
        vente.montant = float(data["montant"])
    db.commit()
    return {"message": "Vente modifiee."}


@app.delete("/api/boutique/ventes/{vente_id}")
def boutique_vente_annul(
    vente_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    vente = db.query(BoutiqueVente).get(vente_id)
    if not vente:
        raise HTTPException(status_code=404, detail="Vente introuvable.")
    db.delete(vente)
    db.commit()
    return {"message": "Vente annulee."}


@app.get("/api/boutique/recettes")
def boutique_recettes_liste(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    recettes = (
        db.query(BoutiqueRecette)
        .order_by(BoutiqueRecette.id.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "montant": r.montant,
            "date_operation": str(r.date_operation),
            "utilisateur": r.utilisateur,
        }
        for r in recettes
    ]


@app.post("/api/boutique/recettes")
def boutique_recette_ajout(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    recette = BoutiqueRecette(
        montant=float(data.get("montant", 0)),
        utilisateur=data.get("utilisateur", ""),
    )
    db.add(recette)
    db.commit()
    db.refresh(recette)
    return {
        "id": recette.id,
        "message": "Recette cloturee et enregistree.",
    }


@app.on_event("startup")
def _creer_tables_boutique():
    from core.database import engine
    from sqlalchemy import text
    try:
        with engine.begin() as conn:
            conn.execute(text(
                "ALTER TABLE produits ADD COLUMN prix_vente FLOAT"
            ))
    except Exception:
        pass
    from models.boutique import (
        BoutiqueStock,
        BoutiqueVente,
        BoutiqueRecette,
    )
    BoutiqueStock.__table__.create(bind=engine, checkfirst=True)
    BoutiqueVente.__table__.create(bind=engine, checkfirst=True)
    BoutiqueRecette.__table__.create(
        bind=engine, checkfirst=True
    )


# ==============================
# EMPLOYES ENOUMECO
# ==============================


def generate_employee_matricule(db: Session) -> str:
    dernier = (
        db.query(Employee)
        .order_by(Employee.id.desc())
        .first()
    )
    numero = (dernier.id + 1) if dernier else 1
    return f"EMP-{numero:04d}"


@app.get(
    "/api/employees",
    response_model=list[EmployeeResponse],
)
def get_employees(
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(Employee).filter(Employee.is_active.is_(True))

    if search:
        motif = f"%{search}%"
        query = query.filter(
            (Employee.matricule.ilike(motif))
            | (Employee.nom.ilike(motif))
            | (Employee.prenom.ilike(motif))
        )

    employees = query.order_by(
        Employee.nom.asc(), Employee.prenom.asc()
    ).all()

    return [
        {
            "id": e.id,
            "matricule": e.matricule,
            "nom": e.nom,
            "prenom": e.prenom,
            "telephone": e.telephone,
            "email": e.email,
            "numero_compte": e.numero_compte,
            "salaire_net": e.salaire_net,
            "service_affecte": e.service_affecte,
            "date_recrutee": e.date_recrutee,
            "is_active": e.is_active,
        }
        for e in employees
    ]


@app.post(
    "/api/employees",
    response_model=EmployeeResponse,
    status_code=201,
)
def create_employee(
    data: EmployeeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    employee = Employee(
        matricule=generate_employee_matricule(db),
        nom=data.nom.strip(),
        prenom=data.prenom.strip(),
        telephone=data.telephone,
        email=data.email,
        numero_compte=data.numero_compte,
        salaire_net=data.salaire_net,
        service_affecte=data.service_affecte,
        date_recrutee=data.date_recrutee,
        is_active=data.is_active,
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return {
        "id": employee.id,
        "matricule": employee.matricule,
        "nom": employee.nom,
        "prenom": employee.prenom,
        "telephone": employee.telephone,
        "email": employee.email,
        "numero_compte": employee.numero_compte,
        "salaire_net": employee.salaire_net,
        "service_affecte": employee.service_affecte,
        "date_recrutee": employee.date_recrutee,
        "is_active": employee.is_active,
    }


@app.put(
    "/api/employees/{employee_id}",
    response_model=EmployeeResponse,
)
def update_employee(
    employee_id: int,
    data: EmployeeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )
    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employe introuvable.",
        )

    updates = data.model_dump(exclude_unset=True)

    if "matricule" in updates and updates["matricule"] is not None:
        existant = (
            db.query(Employee)
            .filter(
                Employee.matricule == updates["matricule"],
                Employee.id != employee_id,
            )
            .first()
        )
        if existant:
            raise HTTPException(
                status_code=409,
                detail="Ce matricule est deja utilise.",
            )

    for key, value in updates.items():
        setattr(employee, key, value)

    db.commit()
    db.refresh(employee)
    return {
        "id": employee.id,
        "matricule": employee.matricule,
        "nom": employee.nom,
        "prenom": employee.prenom,
        "telephone": employee.telephone,
        "email": employee.email,
        "numero_compte": employee.numero_compte,
        "salaire_net": employee.salaire_net,
        "service_affecte": employee.service_affecte,
        "date_recrutee": employee.date_recrutee,
        "is_active": employee.is_active,
    }


@app.delete("/api/employees/{employee_id}")
def delete_employee(
    employee_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    employee = (
        db.query(Employee)
        .filter(Employee.id == employee_id)
        .first()
    )
    if not employee:
        raise HTTPException(
            status_code=404,
            detail="Employe introuvable.",
        )
    employee.is_active = False
    db.commit()
    return {"detail": "Employe supprime."}


# ==============================
# TRANSPORT
# ==============================

MOIS_SCOLAIRES = [
    "Septembre", "Octobre", "Novembre", "DÃ©cembre",
    "Janvier", "FÃ©vrier", "Mars", "Avril", "Mai", "Juin",
]


def _transport_abonnement_response(db, abonnement):
    paiements = (
        db.query(TransportPaiement)
        .filter(
            TransportPaiement.abonnement_id == abonnement.id,
            TransportPaiement.montant.isnot(None),
        )
        .all()
    )
    total = sum(p.montant or 0 for p in paiements)
    frais = abonnement.frais_transport or 0

    if frais > 0 and total >= frais:
        etat = "Payé"
    elif total > 0:
        etat = "Partiel"
    else:
        etat = "Non payé"

    derniere_date = None
    if paiements:
        dates = [
            p.date_paiement for p in paiements if p.date_paiement
        ]
        if dates:
            derniere_date = max(dates)

    return {
        "id": abonnement.id,
        "matricule": abonnement.matricule or "",
        "bus_affecte": abonnement.bus_affecte or "",
        "eleve_nom_prenom": abonnement.eleve_nom_prenom,
        "eleve_lieu": abonnement.lieu_residence,
        "eleve_telephone": abonnement.telephone_parents,
        "classe_id": abonnement.classe_id,
        "school_year_id": abonnement.school_year_id,
        "lieu_residence": abonnement.lieu_residence,
        "telephone_parents": abonnement.telephone_parents,
        "frais_transport": frais,
        "etat_paiement": etat,
        "date_paiement": derniere_date,
        "montant_total_paye": total,
        "mois_payes": [p.mois for p in paiements],
    }


@app.get("/api/transport/abonnements")
def get_transport_abonnements(
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(TransportAbonnement)

    if search:
        motif = f"%{search}%"
        query = query.filter(
            TransportAbonnement.eleve_nom_prenom.ilike(motif)
        )

    abonnements = query.order_by(
        TransportAbonnement.eleve_nom_prenom.asc()
    ).all()

    return [
        _transport_abonnement_response(db, a) for a in abonnements
    ]


@app.post("/api/transport/abonnements", status_code=201)
def create_transport_abonnement(
    data: TransportAbonnementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    abonnement = TransportAbonnement(
        eleve_nom_prenom=data.eleve_nom_prenom.strip(),
        matricule=data.matricule,
        bus_affecte=data.bus_affecte,
        classe_id=data.classe_id,
        school_year_id=data.school_year_id,
        lieu_residence=data.lieu_residence,
        telephone_parents=data.telephone_parents,
        frais_transport=data.frais_transport or 0,
    )
    db.add(abonnement)
    db.commit()
    db.refresh(abonnement)
    return _transport_abonnement_response(db, abonnement)


@app.put("/api/transport/abonnements/{abonnement_id}")
def update_transport_abonnement(
    abonnement_id: int,
    data: TransportAbonnementUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    abonnement = (
        db.query(TransportAbonnement)
        .filter(TransportAbonnement.id == abonnement_id)
        .first()
    )
    if not abonnement:
        raise HTTPException(
            status_code=404, detail="Abonnement introuvable."
        )

    updates = data.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(abonnement, key, value)

    db.commit()
    db.refresh(abonnement)
    return _transport_abonnement_response(db, abonnement)


@app.delete("/api/transport/abonnements/{abonnement_id}")
def delete_transport_abonnement(
    abonnement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    abonnement = (
        db.query(TransportAbonnement)
        .filter(TransportAbonnement.id == abonnement_id)
        .first()
    )
    if not abonnement:
        raise HTTPException(
            status_code=404, detail="Abonnement introuvable."
        )
    db.query(TransportPaiement).filter(
        TransportPaiement.abonnement_id == abonnement_id
    ).delete()
    db.delete(abonnement)
    db.commit()
    return {"detail": "Abonnement supprimÃ©."}


@app.get("/api/transport/abonnements/{abonnement_id}/paiements")
def get_transport_paiements(
    abonnement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    paiements = (
        db.query(TransportPaiement)
        .filter(TransportPaiement.abonnement_id == abonnement_id)
        .all()
    )
    return [
        {
            "id": p.id,
            "mois": p.mois,
            "date_paiement": p.date_paiement,
            "montant": p.montant,
        }
        for p in paiements
    ]


@app.post("/api/transport/paiements")
def create_transport_paiement(
    data: TransportPaiementCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    abonnement = (
        db.query(TransportAbonnement)
        .filter(TransportAbonnement.id == data.abonnement_id)
        .first()
    )
    if not abonnement:
        raise HTTPException(
            status_code=404, detail="Abonnement introuvable."
        )

    if data.mois not in MOIS_SCOLAIRES:
        raise HTTPException(
            status_code=400, detail="Mois invalide."
        )

    paiement = (
        db.query(TransportPaiement)
        .filter(
            TransportPaiement.abonnement_id == data.abonnement_id,
            TransportPaiement.mois == data.mois,
        )
        .first()
    )

    if data.montant in (None, 0) and data.date_paiement is None:
        # Decochage : supprimer le paiement du mois
        if paiement:
            db.delete(paiement)
            db.commit()
        return {"detail": "Paiement du mois annulÃ©."}

    if paiement:
        paiement.date_paiement = data.date_paiement
        paiement.montant = data.montant or 0
    else:
        paiement = TransportPaiement(
            abonnement_id=data.abonnement_id,
            mois=data.mois,
            date_paiement=data.date_paiement,
            montant=data.montant or 0,
        )
        db.add(paiement)

    db.commit()
    return {
        "id": paiement.id,
        "mois": paiement.mois,
        "date_paiement": paiement.date_paiement,
        "montant": paiement.montant,
    }


# ==============================
# GESTION DES BUS
# ==============================


@app.get("/api/transport/buses")
def get_buses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    buses = db.query(Bus).order_by(Bus.immatriculation.asc()).all()
    return [
        {
            "id": b.id,
            "immatriculation": b.immatriculation,
            "chauffeur": b.chauffeur,
            "telephone": b.telephone,
            "date_edition_assurance": b.date_edition_assurance,
            "date_expiration_assurance": b.date_expiration_assurance,
            "date_edition_visite": b.date_edition_visite,
            "date_expiration_visite": b.date_expiration_visite,
            "frais_assurance": b.frais_assurance,
            "date_operation_assurance": b.date_operation_assurance,
            "frais_visite": b.frais_visite,
            "date_operation_visite": b.date_operation_visite,
        }
        for b in buses
    ]


@app.post("/api/transport/buses", status_code=201)
def create_bus(
    data: BusCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existant = (
        db.query(Bus)
        .filter(Bus.immatriculation == data.immatriculation.strip())
        .first()
    )
    if existant:
        raise HTTPException(
            status_code=409,
            detail="Cette immatriculation est deja enregistree.",
        )

    bus = Bus(
        immatriculation=data.immatriculation.strip(),
        chauffeur=data.chauffeur.strip(),
        telephone=data.telephone,
        date_edition_assurance=data.date_edition_assurance,
        date_expiration_assurance=data.date_expiration_assurance,
        date_edition_visite=data.date_edition_visite,
        date_expiration_visite=data.date_expiration_visite,
        frais_assurance=data.frais_assurance,
        date_operation_assurance=data.date_operation_assurance,
        frais_visite=data.frais_visite,
        date_operation_visite=data.date_operation_visite,
    )
    db.add(bus)
    db.commit()
    db.refresh(bus)
    return {"id": bus.id, "detail": "Bus enregistre."}


@app.put("/api/transport/buses/{bus_id}")
def update_bus(
    bus_id: int,
    data: BusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bus = db.query(Bus).filter(Bus.id == bus_id).first()
    if not bus:
        raise HTTPException(status_code=404, detail="Bus introuvable.")

    updates = data.model_dump(exclude_unset=True)
    for key, value in updates.items():
        setattr(bus, key, value)

    db.commit()
    return {"detail": "Bus mis a jour."}


@app.delete("/api/transport/buses/{bus_id}")
def delete_bus(
    bus_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    bus = db.query(Bus).filter(Bus.id == bus_id).first()
    if not bus:
        raise HTTPException(status_code=404, detail="Bus introuvable.")
    db.delete(bus)
    db.commit()
    return {"detail": "Bus supprime."}


# ==============================
# CARBURANT / MECANIQUE
# ==============================


@app.get("/api/transport/carburants")
def get_carburants(
    bus_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(CarburantBus)
    if bus_id:
        query = query.filter(CarburantBus.bus_id == bus_id)
    lignes = query.order_by(CarburantBus.id.desc()).all()
    return [
        {
            "id": x.id,
            "bus_id": x.bus_id,
            "volume_litres": x.volume_litres,
            "kilometrage": x.kilometrage,
            "frais_carburant": x.frais_carburant,
            "derniere_recharge": x.derniere_recharge,
            "montant_carburant": x.montant_carburant,
        }
        for x in lignes
    ]


@app.post("/api/transport/carburants", status_code=201)
def create_carburant(
    data: CarburantBusCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not db.query(Bus).filter(Bus.id == data.bus_id).first():
        raise HTTPException(status_code=404, detail="Bus introuvable.")
    ligne = CarburantBus(
        bus_id=data.bus_id,
        volume_litres=data.volume_litres,
        kilometrage=data.kilometrage,
        frais_carburant=data.frais_carburant,
        derniere_recharge=data.derniere_recharge,
        montant_carburant=data.montant_carburant,
    )
    db.add(ligne)
    db.commit()
    db.refresh(ligne)
    return {"id": ligne.id, "detail": "Recharge enregistree."}


@app.get("/api/transport/mecaniques")
def get_mecaniques(
    bus_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(MecaniqueBus)
    if bus_id:
        query = query.filter(MecaniqueBus.bus_id == bus_id)
    lignes = query.order_by(MecaniqueBus.id.desc()).all()
    return [
        {
            "id": x.id,
            "bus_id": x.bus_id,
            "signalisation_panne": x.signalisation_panne,
            "date_dernier_vidange": x.date_dernier_vidange,
            "montant_vidange": x.montant_vidange,
            "frais_mecanicien": x.frais_mecanicien,
            "date_intervention": x.date_intervention,
            "achat_piece": x.achat_piece,
            "quantite_piece": x.quantite_piece,
            "prix_unitaire": x.prix_unitaire,
            "montant_total_pieces": x.montant_total_pieces,
        }
        for x in lignes
    ]


@app.post("/api/transport/mecaniques", status_code=201)
def create_mecanique(
    data: MecaniqueBusCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not db.query(Bus).filter(Bus.id == data.bus_id).first():
        raise HTTPException(status_code=404, detail="Bus introuvable.")
    ligne = MecaniqueBus(
        bus_id=data.bus_id,
        signalisation_panne=data.signalisation_panne,
        date_dernier_vidange=data.date_dernier_vidange,
        montant_vidange=data.montant_vidange,
        frais_mecanicien=data.frais_mecanicien,
        date_intervention=data.date_intervention,
        achat_piece=data.achat_piece,
        quantite_piece=data.quantite_piece,
        prix_unitaire=data.prix_unitaire,
        montant_total_pieces=data.montant_total_pieces,
    )
    db.add(ligne)
    db.commit()
    db.refresh(ligne)
    return {"id": ligne.id, "detail": "Intervention enregistree."}


@app.get("/api/transport/situation-financiere")
def get_situation_financiere(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    buses = (
        db.query(Bus)
        .order_by(Bus.immatriculation.asc())
        .all()
    )
    resultats = []
    for bus in buses:
        imm = bus.immatriculation
        abonnements = (
            db.query(TransportAbonnement)
            .filter(
                TransportAbonnement.bus_affecte == imm
            )
            .all()
        )
        total_abonnement = sum(
            a.frais_transport or 0
            for a in abonnements
        )
        total_assurance_visite = (
            (bus.frais_assurance or 0)
            + (bus.frais_visite or 0)
        )
        carburants = (
            db.query(CarburantBus)
            .filter(CarburantBus.bus_id == bus.id)
            .all()
        )
        total_carburant = sum(
            x.montant_carburant or 0
            for x in carburants
        )
        mecaniques = (
            db.query(MecaniqueBus)
            .filter(MecaniqueBus.bus_id == bus.id)
            .all()
        )
        total_mecanique = sum(
            (x.frais_mecanicien or 0)
            + (x.quantite_piece or 0)
            * (x.prix_unitaire or 0)
            for x in mecaniques
        )
        resultats.append({
            "immatriculation": imm,
            "total_abonnement": total_abonnement,
            "total_assurance_visite": (
                total_assurance_visite
            ),
            "total_carburant": total_carburant,
            "total_mecanique": total_mecanique,
        })
    return resultats


# ==============================
# MODIFIER / SUPPRIMER GENERIQUE
# ==============================

RESSOURCES_TRANSPORT = {
    "abonnements": TransportAbonnement,
    "paiements": TransportPaiement,
    "buses": Bus,
    "carburants": CarburantBus,
    "mecaniques": MecaniqueBus,
}


@app.put("/api/transport/{ressource}/{item_id}")
def update_transport_generic(
    ressource: str,
    item_id: int,
    data: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    model = RESSOURCES_TRANSPORT.get(ressource)
    if not model:
        raise HTTPException(status_code=404, detail="Ressource inconnue.")
    obj = db.query(model).filter(model.id == item_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Ligne introuvable.")
    for cle, valeur in data.items():
        if cle in ("id", "created_at"):
            continue
        if hasattr(model, cle):
            colonne = getattr(model, cle)
            type_python = getattr(
                colonne.type, "python_type", None
            )
            if (
                isinstance(valeur, str)
                and type_python is not None
                and type_python.__name__ == "date"
            ):
                try:
                    valeur = __import__(
                        "datetime"
                    ).datetime.strptime(
                        valeur, "%Y-%m-%d"
                    ).date()
                except ValueError:
                    pass
            setattr(obj, cle, valeur)
    db.commit()
    return {"detail": "Ligne modifiee."}


@app.delete("/api/transport/{ressource}/{item_id}")
def delete_transport_generic(
    ressource: str,
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    model = RESSOURCES_TRANSPORT.get(ressource)
    if not model:
        raise HTTPException(status_code=404, detail="Ressource inconnue.")
    obj = db.query(model).filter(model.id == item_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="Ligne introuvable.")
    db.delete(obj)
    db.commit()
    return {"detail": "Ligne supprimee."}


# ============================================================
# PRODUITS (ParamÃ©trage > Produit)
# ============================================================
import models.produit  # noqa: F401
from models.produit import Produit


@app.get("/api/produits")
def lister_produits(db: Session = Depends(get_db)):
    produits = db.query(Produit).order_by(Produit.id.desc()).all()
    return [
        {
            "id": pr.id,
            "nom": pr.nom,
            "reference": pr.reference,
            "prix_achat": pr.prix_achat,
            "prix_vente": pr.prix_vente,
            "quantite": pr.quantite,
            "quantite_initiale": pr.quantite_initiale,
            "date_expiration": (
                pr.date_expiration.strftime("%Y-%m-%d")
                if pr.date_expiration else ""
            ),
            "date_enregistrement": (
                pr.date_enregistrement.strftime("%Y-%m-%d")
                if pr.date_enregistrement else ""
            ),
            "montant_total": pr.montant_total,
        }
        for pr in produits
    ]


@app.post("/api/produits", status_code=201)
def creer_produit(data: dict, db: Session = Depends(get_db)):
    from datetime import datetime

    def _date(v):
        return (
            datetime.strptime(v, "%Y-%m-%d")
            if v else None
        )

    prix = float(data.get("prix_achat") or 0)
    prix_vente = float(data.get("prix_vente") or 0)
    quantite = int(data.get("quantite") or 0)
    pr = Produit(
        prix_vente=prix_vente,
        nom=data.get("nom") or "",
        reference=data.get("reference"),
        prix_achat=prix,
        quantite=quantite,
        quantite_initiale=int(
            data.get("quantite_initiale") or 0
        ),
        date_expiration=_date(data.get("date_expiration")),
        date_enregistrement=_date(data.get("date_enregistrement")),
        montant_total=prix * quantite,
    )
    db.add(pr)
    db.commit()
    db.refresh(pr)
    return {"id": pr.id, "message": "Produit cree"}


@app.put("/api/produits/{produit_id}")
def modifier_produit(
    produit_id: int, data: dict, db: Session = Depends(get_db)
):
    from datetime import datetime

    def _date(v):
        return (
            datetime.strptime(v, "%Y-%m-%d")
            if v else None
        )

    pr = db.query(Produit).filter(Produit.id == produit_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    prix = float(data.get("prix_achat") or 0)
    quantite = int(data.get("quantite") or 0)
    pr.nom = data.get("nom") or pr.nom
    pr.reference = data.get("reference")
    pr.prix_achat = prix
    pr.prix_vente = float(data.get("prix_vente") or 0)
    pr.quantite = quantite
    pr.quantite_initiale = int(
        data.get("quantite_initiale") or 0
    )
    pr.date_expiration = _date(data.get("date_expiration"))
    pr.date_enregistrement = _date(data.get("date_enregistrement"))
    pr.montant_total = prix * quantite
    db.commit()
    return {"message": "Produit modifie"}


@app.delete("/api/produits/{produit_id}")
def supprimer_produit(produit_id: int, db: Session = Depends(get_db)):
    pr = db.query(Produit).filter(Produit.id == produit_id).first()
    if not pr:
        raise HTTPException(status_code=404, detail="Produit introuvable")
    db.delete(pr)
    db.commit()
    return {"message": "Produit supprime"}

class PayrollEntry(Base):
    __tablename__ = "payroll_entries"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    matricule = Column(String, index=True, nullable=False)
    nom = Column(String)
    prenom = Column(String)
    numero_compte = Column(String)
    fonction = Column(String)
    salaire_base = Column(Float, default=0)
    indemnite = Column(Float, default=0)
    prime = Column(Float, default=0)
    salaire_brut = Column(Float, default=0)
    avances = Column(Float, default=0)
    cotisation_idv = Column(Float, default=0)
    cotisation_patronale = Column(Float, default=0)
    igr = Column(Float, default=0)
    salaire_net = Column(Float, default=0)
    telephone = Column(String)
    adresse = Column(String)
    email = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    date_paiement = Column(String)
    date_recrutement = Column(String)

# Creer la table payroll_entries (idempotent)
# Migration : retirer la contrainte UNIQUE sur matricule (multi-periodes)
with engine.begin() as _conn:
    try:
        _indexes = _conn.execute(_sa_text("PRAGMA index_list(payroll_entries)")).fetchall()
    except Exception:
        _indexes = []
    _doit_migrer = False
    for _idx in _indexes:
        if _idx[2]:  # index unique
            _infos = _conn.execute(_sa_text(f"PRAGMA index_info({_idx[1]})")).fetchall()
            if any(_col[2] == "matricule" for _col in _infos):
                _doit_migrer = True
                break
    if _doit_migrer:
        _conn.execute(_sa_text("ALTER TABLE payroll_entries RENAME TO payroll_entries_old"))
        print("[MIGRATION] Contrainte UNIQUE sur matricule retiree.")

Base.metadata.create_all(bind=engine)

# Migration : ajouter created_at si absent, puis renseigner les existants
from sqlalchemy import text as _sa_text
with engine.begin() as _conn:
    _cols = [
        row[1] for row in _conn.execute(
            _sa_text("PRAGMA table_info(payroll_entries)")
        ).fetchall()
    ]
    if "created_at" not in _cols:
        _conn.execute(_sa_text(
            "ALTER TABLE payroll_entries "
            "ADD COLUMN created_at DATETIME"
        ))
    _conn.execute(_sa_text(
        "UPDATE payroll_entries SET created_at = CURRENT_TIMESTAMP "
        "WHERE created_at IS NULL"
    ))
    if "date_paiement" not in [
        row[1] for row in _conn.execute(
            _sa_text("PRAGMA table_info(payroll_entries)")
        ).fetchall()
    ]:
        _conn.execute(_sa_text(
            "ALTER TABLE payroll_entries "
            "ADD COLUMN date_paiement VARCHAR"
        ))
    if "date_recrutement" not in [
        row[1] for row in _conn.execute(
            _sa_text("PRAGMA table_info(payroll_entries)")
        ).fetchall()
    ]:
        _conn.execute(_sa_text(
            "ALTER TABLE payroll_entries "
            "ADD COLUMN date_recrutement VARCHAR"
        ))
    _tables_pay = [
        row[0] for row in _conn.execute(_sa_text(
            "SELECT name FROM sqlite_master "
            "WHERE type='table'"
        )).fetchall()
    ]
    if "paiements_salaire" in _tables_pay:
        _conn.execute(_sa_text(
            "UPDATE payroll_entries SET date_paiement = ("
            "SELECT date_paiement FROM paiements_salaire "
            "ORDER BY id DESC LIMIT 1"
            ") WHERE date_paiement IS NULL"
        ))

# Copier les donnees de l'ancienne table (migration multi-periodes)
with engine.begin() as _conn:
    _tables = [row[0] for row in _conn.execute(_sa_text(
        "SELECT name FROM sqlite_master WHERE type='table'"
    )).fetchall()]
    if "payroll_entries_old" in _tables and "payroll_entries" in _tables:
        _conn.execute(_sa_text(
            "INSERT INTO payroll_entries SELECT * FROM payroll_entries_old"
        ))
        _conn.execute(_sa_text("DROP TABLE payroll_entries_old"))
        print("[MIGRATION] Donnees copiees, ancienne table supprimee.")



@app.get("/api/payroll")
def lister_payroll(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    entrees = db.query(PayrollEntry).order_by(PayrollEntry.id.asc()).all()
    return [
        {
            "id": e.id, "matricule": e.matricule, "nom": e.nom, "prenom": e.prenom,
            "numero_compte": e.numero_compte, "fonction": e.fonction,
            "salaire_base": e.salaire_base, "indemnite": e.indemnite, "prime": e.prime,
            "salaire_brut": e.salaire_brut, "avances": e.avances,
            "cotisation_idv": e.cotisation_idv, "cotisation_patronale": e.cotisation_patronale,
            "igr": e.igr, "salaire_net": e.salaire_net,
            "telephone": e.telephone,
            "adresse": e.adresse,
            "email": e.email,
            "created_at": (
                e.created_at.isoformat() if e.created_at else None
            ),
            "date_paiement": e.date_paiement,
            "date_recrutement": e.date_recrutement,
        }
        for e in entrees
    ]


@app.post("/api/payroll")
def enregistrer_payroll(data: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    matricule = (data.get("matricule") or "").strip()
    if not matricule:
        raise HTTPException(status_code=400, detail="Matricule requis")
    date_paiement = (data.get("date_paiement") or "").strip()
    entry = db.query(PayrollEntry).filter(
        PayrollEntry.matricule == matricule,
        PayrollEntry.date_paiement == date_paiement
    ).first()
    if entry is None:
        entry = PayrollEntry(matricule=matricule, date_paiement=date_paiement)
        db.add(entry)
    if data.get("date_recrutement"):
        entry.date_recrutement = data.get("date_recrutement")
    entry.nom = data.get("nom")
    entry.prenom = data.get("prenom")
    entry.numero_compte = data.get("numero_compte")
    entry.fonction = data.get("fonction")
    entry.telephone = data.get("telephone")
    entry.adresse = data.get("adresse")
    entry.email = data.get("email")
    for champ in (
        "salaire_base", "indemnite", "prime", "salaire_brut", "avances",
        "cotisation_idv", "cotisation_patronale", "igr", "salaire_net",
    ):
        setattr(entry, champ, float(data.get(champ) or 0))
    db.commit()
    return {"message": "Salaire enregistre", "matricule": matricule}


@app.delete("/api/payroll/{matricule}")
def supprimer_payroll(matricule: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    entry = db.query(PayrollEntry).filter(PayrollEntry.matricule == matricule).first()
    if entry:
        db.delete(entry)
        db.commit()
    return {"message": "Salaire supprime"}

class BulletinPaie(Base):
    __tablename__ = "bulletins_paie"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    matricule = Column(String, index=True, nullable=False)
    nom = Column(String)
    prenom = Column(String)
    fonction = Column(String)
    numero_compte = Column(String)
    mois = Column(String, index=True)
    annee = Column(Integer, index=True)
    salaire_base = Column(Float, default=0)
    indemnite = Column(Float, default=0)
    prime = Column(Float, default=0)
    salaire_brut = Column(Float, default=0)
    avances = Column(Float, default=0)
    cotisation_idv = Column(Float, default=0)
    cotisation_patronale = Column(Float, default=0)
    igr = Column(Float, default=0)
    salaire_net = Column(Float, default=0)




@app.post("/api/bulletins")
def enregistrer_bulletin(data: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    matricule = (data.get("matricule") or "").strip()
    if not matricule:
        raise HTTPException(status_code=400, detail="Matricule requis")
    mois = data.get("mois") or ""
    annee = int(data.get("annee") or 0)
    bulletin = db.query(BulletinPaie).filter(
        BulletinPaie.matricule == matricule,
        BulletinPaie.mois == mois,
        BulletinPaie.annee == annee,
    ).first()
    if bulletin is None:
        bulletin = BulletinPaie(matricule=matricule, mois=mois, annee=annee)
        db.add(bulletin)
    for champ in ("nom", "prenom", "fonction", "numero_compte"):
        setattr(bulletin, champ, data.get(champ))
    for champ in (
        "salaire_base", "indemnite", "prime", "salaire_brut", "avances",
        "cotisation_idv", "cotisation_patronale", "igr", "salaire_net",
    ):
        setattr(bulletin, champ, float(data.get(champ) or 0))
    db.commit()
    return {"message": "Bulletin enregistre", "id": bulletin.id}


@app.get("/api/bulletins")
def lister_bulletins(
    matricule: str = Query(None),
    mois: str = Query(None),
    annee: int = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(BulletinPaie)
    if matricule:
        query = query.filter(BulletinPaie.matricule == matricule)
    if mois:
        query = query.filter(BulletinPaie.mois == mois)
    if annee:
        query = query.filter(BulletinPaie.annee == annee)
    resultats = query.order_by(BulletinPaie.annee.desc(), BulletinPaie.id.desc()).all()
    return [
        {
            "id": b.id, "matricule": b.matricule, "nom": b.nom, "prenom": b.prenom,
            "fonction": b.fonction, "numero_compte": b.numero_compte,
            "mois": b.mois, "annee": b.annee,
            "salaire_base": b.salaire_base, "indemnite": b.indemnite, "prime": b.prime,
            "salaire_brut": b.salaire_brut, "avances": b.avances,
            "cotisation_idv": b.cotisation_idv, "cotisation_patronale": b.cotisation_patronale,
            "igr": b.igr, "salaire_net": b.salaire_net,
        }
        for b in resultats
    ]


# --- Colonnes coordonnees pour payroll_entries (migration idempotente) ---
from sqlalchemy import text as _text
try:
    with _engine.connect() as _conn:
        for _col in ("telephone", "adresse", "email"):
            try:
                _conn.execute(_text(
                    "ALTER TABLE payroll_entries ADD COLUMN " + _col + " VARCHAR"
                ))
            except Exception:
                pass
except Exception:
    pass

# --- Migration : coordonnees payroll_entries (idempotent) ---
from sqlalchemy import text as _text
try:
    with engine.connect() as _conn:
        for _col in ("telephone", "adresse", "email"):
            try:
                _conn.execute(_text(
                    "ALTER TABLE payroll_entries ADD COLUMN " + _col + " VARCHAR"
                ))
            except Exception:
                pass
except Exception:
    pass


class PaiementSalaire(Base):
    __tablename__ = "paiements_salaire"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    date_paiement = Column(String, nullable=False)
    montant_total = Column(Float, nullable=False, default=0.0)
    cree_le = Column(DateTime, default=datetime.utcnow)


@app.post("/api/payroll/paiements-salaire")
def enregistrer_paiement_salaire(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Enregistre le Total Salaire Net avec sa date de paiement."""
    date_paiement = str(payload.get("date_paiement") or "").strip()
    try:
        montant_total = float(payload.get("montant_total") or 0)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=400,
            detail="montant_total doit etre un nombre.",
        )
    if not date_paiement:
        raise HTTPException(
            status_code=400,
            detail="La date de paiement est requise.",
        )
    paiement = PaiementSalaire(
        date_paiement=date_paiement,
        montant_total=montant_total,
    )
    db.add(paiement)
    db.query(PayrollEntry).update(
        {PayrollEntry.date_paiement: date_paiement}
    )
    db.commit()
    db.refresh(paiement)
    return {
        "id": paiement.id,
        "date_paiement": paiement.date_paiement,
        "montant_total": paiement.montant_total,
        "cree_le": paiement.cree_le.isoformat() if paiement.cree_le else None,
    }


@app.get("/api/payroll/paiements-salaire")
def lister_paiements_salaire(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Liste des totaux de salaire net enregistres."""
    resultats = (
        db.query(PaiementSalaire)
        .order_by(PaiementSalaire.id.desc())
        .all()
    )
    return [
        {
            "id": p.id,
            "date_paiement": p.date_paiement,
            "montant_total": p.montant_total,
            "cree_le": p.cree_le.isoformat() if p.cree_le else None,
        }
        for p in resultats
    ]



@app.delete("/api/payroll/paiements-salaire/{paiement_id}")
def supprimer_paiement_salaire(
    paiement_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Supprime un total de salaire net enregistre."""
    paiement = db.query(PaiementSalaire).filter(
        PaiementSalaire.id == paiement_id
    ).first()
    if not paiement:
        raise HTTPException(
            status_code=404,
            detail="Paiement de salaire introuvable.",
        )
    db.delete(paiement)
    db.commit()
    return {"message": "Total de salaire net supprime."}

# --- Creation de la table paiements_salaire (idempotent) ---


# ==================== GESTION DES UTILISATEURS ====================
from passlib.context import CryptContext as _CryptContext
_pwd_ctx = _CryptContext(schemes=["bcrypt"], deprecated="auto")


class PermissionUtilisateur(Base):
    __tablename__ = "permissions_utilisateur"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    module = Column(String(100), nullable=False)
    onglet = Column(String(100), nullable=False, default="")
    peut_acceder = Column(Boolean, nullable=False, default=True)


class HistoriqueConnexion(Base):
    __tablename__ = "historique_connexions"
    __table_args__ = {"extend_existing": True}

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    matricule = Column(String(50), nullable=False)
    horodatage = Column(DateTime, default=datetime.utcnow)
    succes = Column(Boolean, nullable=False, default=False)
    adresse_ip = Column(String(50), nullable=True)


def _exiger_admin(current_user: User):
    if current_user.role not in (
        "super_admin", "admin", "administrateur",
    ):
        raise HTTPException(
            status_code=403,
            detail="Acces reserve aux administrateurs.",
        )
    return current_user


@app.get("/api/users")
def lister_utilisateurs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _exiger_admin(current_user)
    utilisateurs = db.query(User).order_by(User.id).all()
    from models.employee import Employee
    import re

    def _norm(texte):
        return re.sub(r"\s+", " ", (texte or "").strip().upper())

    employes = db.query(Employee).all()
    employes_par_matricule = {e.matricule: e for e in employes}
    employes_par_nom = {}
    for e in employes:
        employes_par_nom[_norm(f"{e.nom} {e.prenom}")] = e

    fonctions_paie = {}
    for fiche in db.query(PayrollEntry).order_by(PayrollEntry.id.asc()).all():
        f_paie = (fiche.fonction or "").strip()
        if f_paie:
            fonctions_paie[str(fiche.matricule).strip()] = f_paie

    resultat = []
    for u in utilisateurs:
        employe = employes_par_matricule.get(u.username)
        if not employe and u.full_name:
            employe = employes_par_nom.get(_norm(u.full_name))
        resultat.append({
            "id": u.id,
            "matricule": u.username,
            "nom_complet": u.full_name,
            "email": u.email,
            "role": u.role,
            "fonction": fonctions_paie.get(str(u.username).strip()) or ((employe.service_affecte or "") if employe else ""),
            "actif": u.is_active,
            "derniere_connexion": (
                u.last_login.isoformat() if u.last_login else None
            ),
        })
    return resultat


@app.post("/api/users")
def creer_utilisateur(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _exiger_admin(current_user)
    matricule = str(payload.get("matricule") or "").strip()
    mot_de_passe = str(payload.get("mot_de_passe") or "").strip()
    if not matricule or not mot_de_passe:
        raise HTTPException(
            status_code=400,
            detail="Matricule et mot de passe requis.",
        )
    if db.query(User).filter(User.username == matricule).first():
        raise HTTPException(
            status_code=400,
            detail="Un utilisateur avec ce matricule existe deja.",
        )
    utilisateur = User(
        username=matricule,
        password_hash=_pwd_ctx.hash(mot_de_passe),
        full_name=str(payload.get("nom_complet") or matricule),
        email=payload.get("email"),
        role=str(payload.get("role") or "utilisateur"),
        is_active=bool(payload.get("actif", True)),
        fonction=str(payload.get("fonction") or ""),
    )
    db.add(utilisateur)
    db.commit()
    db.refresh(utilisateur)
    return {"id": utilisateur.id, "matricule": utilisateur.username}


@app.put("/api/users/{user_id}")
def modifier_utilisateur(
    user_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _exiger_admin(current_user)
    utilisateur = db.query(User).filter(User.id == user_id).first()
    if not utilisateur:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    if payload.get("nom_complet"):
        utilisateur.full_name = str(payload["nom_complet"])
    if payload.get("email") is not None:
        utilisateur.email = payload["email"]
    if payload.get("role"):
        utilisateur.role = str(payload["role"])
    if "actif" in payload:
        utilisateur.is_active = bool(payload["actif"])
    if payload.get("fonction") is not None:
        utilisateur.fonction = str(payload["fonction"])
    if payload.get("mot_de_passe"):
        utilisateur.password_hash = _pwd_ctx.hash(
            str(payload["mot_de_passe"])
        )
        utilisateur.is_active = True
    db.commit()
    return {"id": utilisateur.id, "matricule": utilisateur.username}


@app.delete("/api/users/{user_id}")
def supprimer_utilisateur(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _exiger_admin(current_user)
    if current_user.id == user_id:
        raise HTTPException(
            status_code=400,
            detail="Impossible de supprimer votre propre compte.",
        )
    utilisateur = db.query(User).filter(User.id == user_id).first()
    if not utilisateur:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    db.query(PermissionUtilisateur).filter(
        PermissionUtilisateur.user_id == user_id
    ).delete()
    db.delete(utilisateur)
    db.commit()
    return {"detail": "Utilisateur supprime."}


@app.get("/api/users/me/permissions")
def mes_permissions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Permissions du module et des onglets pour l'utilisateur connecte."""
    if current_user.role in (
        "super_admin", "admin", "administrateur",
    ):
        return {
            "acces_complet": True,
            "modules": [],
            "onglets": {},
        }
    permissions = db.query(PermissionUtilisateur).filter(
        PermissionUtilisateur.user_id == current_user.id,
        PermissionUtilisateur.peut_acceder == True,
    ).all()
    modules = sorted({p.module for p in permissions})
    onglets = {}
    for perm in permissions:
        onglets.setdefault(perm.module, [])
        if perm.onglet and perm.onglet not in onglets[perm.module]:
            onglets[perm.module].append(perm.onglet)
    return {
        "acces_complet": False,
        "modules": modules,
        "onglets": onglets,
    }


@app.get("/api/users/{user_id}/permissions")
def lister_permissions(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _exiger_admin(current_user)
    permissions = db.query(PermissionUtilisateur).filter(
        PermissionUtilisateur.user_id == user_id
    ).all()
    return [
        {
            "id": perm.id,
            "module": perm.module,
            "onglet": perm.onglet,
            "peut_acceder": perm.peut_acceder,
        }
        for perm in permissions
    ]


@app.put("/api/users/{user_id}/permissions")
def enregistrer_permissions(
    user_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _exiger_admin(current_user)
    utilisateur = db.query(User).filter(User.id == user_id).first()
    if not utilisateur:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable.")
    db.query(PermissionUtilisateur).filter(
        PermissionUtilisateur.user_id == user_id
    ).delete()
    for perm in payload.get("permissions", []):
        db.add(PermissionUtilisateur(
            user_id=user_id,
            module=str(perm.get("module") or ""),
            onglet=str(perm.get("onglet") or ""),
            peut_acceder=bool(perm.get("peut_acceder", True)),
        ))
    db.commit()
    return {"detail": "Permissions enregistrees."}


@app.get("/api/users/historique-connexions")
def historique_connexions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _exiger_admin(current_user)
    entrees = (
        db.query(HistoriqueConnexion)
        .order_by(HistoriqueConnexion.horodatage.desc())
        .limit(200)
        .all()
    )
    return [
        {
            "id": h.id,
            "matricule": h.matricule,
            "horodatage": h.horodatage.isoformat() if h.horodatage else None,
            "succes": h.succes,
            "adresse_ip": h.adresse_ip,
        }
        for h in entrees
    ]


@app.post("/api/users/importer")
def importer_utilisateurs(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Importe des matricules (Employes Enoumeco / Enseignants)
    comme utilisateurs. Mot de passe par defaut : enoumeco123."""
    _exiger_admin(current_user)
    crees = 0
    ignores = 0
    if payload.get("remplacer"):
        for u in db.query(User).all():
            if (u.role or "").lower() != "admin" and u.username != "admin":
                db.delete(u)
        db.commit()
    for u in payload.get("utilisateurs", []):
        matricule = str(u.get("matricule") or "").strip()
        if not matricule:
            continue
        if db.query(User).filter(User.username == matricule).first():
            ignores += 1
            continue
        db.add(User(
            username=matricule,
            password_hash=_pwd_ctx.hash("enoumeco123"),
            full_name=str(u.get("nom_complet") or matricule),
            role=str(u.get("role") or "utilisateur"),
        ))
        crees += 1
    db.commit()
    return {"crees": crees, "ignores": ignores}


Base.metadata.create_all(bind=engine)


@app.get("/api/auth/fonction")
def rechercher_fonction(
    matricule: str = Query(...),
    db: Session = Depends(get_db),
):
    """Renvoie la fonction/service et les classes d'un matricule.
    - Employe Enoumeco : service_affecte
    - Enseignant : fonction 'Enseignant' + ses classes attribuees"""
    from models.employee import Employee
    from models.teacher import Teacher, TeacherClass
    from models.classroom import Classroom

    matricule = matricule.strip()
    fiche_paie = db.query(PayrollEntry).filter(
        PayrollEntry.matricule == matricule,
        PayrollEntry.fonction.isnot(None),
        PayrollEntry.fonction != "",
    ).order_by(PayrollEntry.id.desc()).first()
    fonction_paie = (fiche_paie.fonction or "").strip() if fiche_paie else ""
    employe = db.query(Employee).filter(
        Employee.matricule == matricule
    ).first()

    if not employe:
        from models.user import User
        import re

        def _norm(texte):
            return re.sub(r"\s+", " ", (texte or "").strip().upper())

        utilisateur = db.query(User).filter(
            User.username == matricule
        ).first()

        if utilisateur and utilisateur.full_name:
            nom_user = _norm(utilisateur.full_name)
            candidats = db.query(Employee).all()
            for e in candidats:
                nom_employe = _norm(f"{e.nom} {e.prenom}")
                if nom_employe == nom_user:
                    employe = e
                    break
    if employe:
        return {
            "type": "employe",
            "fonction": fonction_paie or employe.service_affecte or "",
            "classes": [],
        }
    enseignant = db.query(Teacher).filter(
        Teacher.matricule == matricule
    ).first()
    if enseignant:
        liaisons = db.query(TeacherClass).filter(
            TeacherClass.teacher_id == enseignant.id
        ).all()
        classes = []
        for liaison in liaisons:
            classe = db.query(Classroom).filter(
                Classroom.id == liaison.classe_id
            ).first()
            if classe:
                classes.append(classe.nom)
        return {
            "type": "enseignant",
            "fonction": fonction_paie or "Enseignant",
            "classes": classes,
        }
    return {"type": "inconnu", "fonction": fonction_paie, "classes": []}


_ZK_ETAT = {"jusqua": 0.0}


def trouver_ip_terminal_zkteco(port=4370):
    import socket
    import sys
    from pathlib import Path
    from concurrent.futures import ThreadPoolExecutor

    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        base = Path(__file__).parent
    cache = base / "zkteco_ip.txt"
    defaut = "192.168.1.110"

    def ouvert(ip, delai=0.4):
        try:
            with socket.create_connection((ip, port), timeout=delai):
                return True
        except OSError:
            return False

    candidats = []
    try:
        if cache.exists():
            candidats.append(cache.read_text(encoding="utf-8").strip())
    except Exception:
        pass
    candidats.append(defaut)
    for ip in candidats:
        if ip and ouvert(ip, 1.0):
            return ip

    reseaux = set()
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            reseaux.add(info[4][0].rsplit(".", 1)[0])
    except Exception:
        pass
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        reseaux.add(s.getsockname()[0].rsplit(".", 1)[0])
        s.close()
    except Exception:
        pass
    ips = [
        r + "." + str(n)
        for r in reseaux
        if not r.startswith("127.") and not r.startswith("169.254.")
        for n in range(1, 255)
    ]
    with ThreadPoolExecutor(max_workers=64) as ex:
        resultats = list(ex.map(ouvert, ips))
    trouves = [ip for ip, ok in zip(ips, resultats) if ok]
    if trouves:
        try:
            cache.write_text(trouves[0], encoding="utf-8")
        except Exception:
            pass
        return trouves[0]
    return defaut


@app.post("/api/sync-zkteco-direct")
def synchroniser_zkteco_direct(
    db: Session = Depends(get_db),
    current_user: User = Depends(
        get_current_user
    ),
):
    import sqlite3
    try:
        from zk import ZK
    except Exception as e:
        print("ZK IMPORT ERROR:", repr(e))
        return {
            "erreur": "pyzk non"
            " installe : " + str(e)
        }
    import time as _t
    if _ZK_ETAT["jusqua"] > _t.time():
        return {
            "terminal_en_ligne": False,
            "erreur": "connexion terminal : hors ligne",
        }
    ip = trouver_ip_terminal_zkteco()
    port = 4370
    zk = ZK(
        ip,
        port=port,
        timeout=5,
        password=0
    )
    try:
        conn = zk.connect()
    except Exception as e:
        print("ZK CONNECT ERROR:", repr(e))
        _ZK_ETAT["jusqua"] = _t.time() + 30
        return {
            "terminal_en_ligne": False,
            "erreur": "connexion"
            " terminal : " + str(e)
        }
    try:
        pointages = (
            conn.get_attendance()
        )
    finally:
        conn.disconnect()
    chemin_db = str(
        Path.cwd() / "enoumeco.db"
    )
    conn2 = sqlite3.connect(
        chemin_db
    )
    cur2 = conn2.cursor()
    cur2.execute(
        "CREATE TABLE IF NOT EXISTS"
        " zkteco_pointages ("
        " id INTEGER PRIMARY KEY"
        " AUTOINCREMENT,"
        " matricule TEXT NOT NULL,"
        " date_pointage TEXT NOT NULL,"
        " heure TEXT NOT NULL,"
        " type_pointage TEXT,"
        " UNIQUE(matricule,"
        " date_pointage, heure))"
    )
    conn2.commit()
    importes = 0
    for p in pointages:
        matricule = str(
            p.user_id
        )
        dt = p.timestamp
        date_str = dt.strftime(
            "%Y-%m-%d"
        )
        heure_str = dt.strftime(
            "%H:%M:%S"
        )
        type_pointage = str(
            p.punch
        ) if p.punch else "I"
        cur2.execute(
            "SELECT 1 FROM"
            " zkteco_pointages"
            " WHERE matricule = ?"
            " AND date_pointage = ?"
            " AND heure = ?",
            (
                matricule,
                date_str,
                heure_str,
            ),
        )
        if cur2.fetchone():
            continue
        cur2.execute(
            "INSERT INTO"
            " zkteco_pointages"
            " (matricule,"
            " date_pointage, heure,"
            " type_pointage)"
            " VALUES (?, ?, ?, ?)",
            (
                matricule,
                date_str,
                heure_str,
                type_pointage,
            ),
        )
        importes += 1
    # Historique : une ligne
    # par (matricule, date)
    from datetime import datetime as _dt
    date_eval = _dt.now().strftime("%Y-%m-%d")
    jours_fr = [
        "Lundi", "Mardi",
        "Mercredi", "Jeudi",
        "Vendredi",
    ]
    d_jour = _dt.strptime(
        date_eval, "%Y-%m-%d"
    )
    crees = 0
    mis_a_jour = 0
    if d_jour.weekday() <= 4:
        jour_fr = jours_fr[
            d_jour.weekday()
        ]
        jour_col = jour_fr.lower()
        cur2.execute(
            "SELECT heure_entree,"
            " heure_sortie"
            " FROM horaires_travail"
            " WHERE jour = ?",
            (jour_fr,),
        )
        hrows = cur2.fetchall()
        attendu = 0
        for h in hrows:
            he = h[0].split(":")
            hs = h[1].split(":")
            attendu += (
                int(hs[0]) * 60
                + int(hs[1])
                - int(he[0]) * 60
                - int(he[1])
            )
        cur2.execute(
            "SELECT matricule, nom_prenom, fonction,"
            " salaire_base, retenu_minute_heure"
            " FROM retentions_ponctualites"
        )
        retentions = {
            r[0]: r
            for r in cur2.fetchall()
        }
        for badge, retenue in sorted(
            retentions.items()
        ):
            cur2.execute(
                "SELECT heure"
                " FROM zkteco_pointages"
                " WHERE matricule = ?"
                " AND date_pointage = ?"
                " ORDER BY heure",
                (badge, date_eval),
            )
            heures = [
                r[0]
                for r in cur2.fetchall()
            ]
            if not heures:
                travaille = 0
                absence = attendu
            elif len(heures) == 1:
                travaille = attendu // 2
                absence = (
                    attendu - travaille
                )
            else:
                h1 = heures[0].split(":")
                h2 = heures[-1].split(":")
                travaille = (
                    int(h2[0]) * 60
                    + int(h2[1])
                    - int(h1[0]) * 60
                    - int(h1[1])
                )
                if travaille < 0:
                    travaille = 0
                absence = max(
                    0,
                    attendu - travaille,
                )
            cur2.execute(
                "SELECT salaire_base,"
                " retenu_minute_heure,"
                " COALESCE(journee,"
                " 'Une seule'),"
                " COALESCE(nombre_heures,"
                " '')"
                " FROM"
                " retentions_ponctualites"
                " WHERE matricule = ?",
                (badge,),
            )
            r3 = cur2.fetchone()
            salaire_base = (
                r3[0] or 0
            ) if r3 else 0
            try:
                heures_taux = float(
                    r3[3] or 0
                ) if r3 and len(r3) > 3 else 0.0
            except (TypeError, ValueError):
                heures_taux = 0.0
            if heures_taux > 0:
                taux = (
                    float(salaire_base or 0)
                    / (heures_taux * 60 * 20)
                )
            else:
                taux = (
                    r3[1] or 0
                ) if r3 else 0
            journee = (
                r3[2]
                if r3 and len(r3) > 2
                else "Une seule"
            )
            cur2.execute(
                "SELECT periode,"
                " heure_entree,"
                " heure_sortie"
                " FROM horaires_travail"
                " WHERE jour = ?",
                (jour_fr,),
            )
            horaires_jour = {}
            for hrow in cur2.fetchall():
                horaires_jour[
                    hrow[0]
                ] = (
                    hrow[1],
                    hrow[2],
                )
            h_matin = (
                horaires_jour.get(
                    "matin"
                )
            )
            h_apres = (
                horaires_jour.get(
                    "apres_midi"
                )
            )
            if not h_matin:
                h_matin = (
                    "00:00",
                    "00:00",
                )
            entree_fixee = h_matin[0]
            if (
                journee == "Double"
                and h_apres
            ):
                sortie_fixee = (
                    h_apres[1]
                )
            else:
                sortie_fixee = (
                    h_matin[1]
                )
            def _mn(v):
                p = str(
                    v or "00:00"
                ).split(":")
                return (
                    int(p[0]) * 60
                    + int(p[1])
                )
            entree = ""
            sortie = ""
            for i, h in enumerate(
                heures
            ):
                if i % 2 == 0:
                    entree = (
                        h[:5]
                    )
                else:
                    sortie = (
                        h[:5]
                    )
            cumulation = 0
            if entree:
                cumulation += max(
                    0,
                    _mn(entree)
                    - _mn(
                        entree_fixee
                    ),
                )
            if sortie:
                cumulation += max(
                    0,
                    _mn(
                        sortie_fixee
                    )
                    - _mn(sortie),
                )
            retenu_retard = (
                cumulation * taux
            )
            retenu_absence = (
                absence * taux
            )
            if entree or sortie:
                retenu_absence = 0
            salaire_net = (
                salaire_base
                - retenu_retard
                - retenu_absence
            )
            entree = ""
            sortie = ""
            for i, h in enumerate(
                heures
            ):
                if i % 2 == 0:
                    entree = (
                        h[:5]
                    )
                else:
                    sortie = (
                        h[:5]
                    )
            cur2.execute(
                "SELECT id"
                " FROM"
                " evaluations_ponctualites"
                " WHERE matricule = ?"
                " AND date(date) = ?"
                " AND COALESCE("
                " est_supprime, 0) = 0",
                (badge, date_eval),
            )
            existant = (
                cur2.fetchone()
            )
            if existant:
                cur2.execute(
                    "SELECT COALESCE(heure_entree_" + jour_col + ", ''),"
                    " COALESCE(heure_sortie_" + jour_col + ", '')"
                    " FROM evaluations_ponctualites WHERE id = ?",
                    (existant[0],),
                )
                deja_pointe = cur2.fetchone()
                if deja_pointe and (
                    str(deja_pointe[0]).strip()
                    or str(deja_pointe[1]).strip()
                ):
                    retenu_absence = 0
                    salaire_net = salaire_base - retenu_retard
            if existant:
                if heures:
                    cur2.execute(
                        "UPDATE"
                        " evaluations_ponctualites"
                        " SET heure_entree_"
                        + jour_col
                        + " = ?,"
                        " heure_sortie_"
                        + jour_col
                        + " = ?,"
                        " minutes_"
                        + jour_col
                        + " = ?,"
                        " retenu_retard = ?,"
                        " retenu_absence = ?,"
                        " salaire_net = ?,"
                        " cumulation_totale = ?"
                        " WHERE id = ?",
                        (
                            entree,
                            sortie,
                            travaille,
                            retenu_retard,
                            retenu_absence,
                            salaire_net,
                            cumulation,
                            existant[0],
                        ),
                    )
                else:
                    cur2.execute(
                        "UPDATE"
                        " evaluations_ponctualites"
                        " SET retenu_retard = ?,"
                        " retenu_absence = ?,"
                        " salaire_net = ?,"
                        " cumulation_totale = ?"
                        " WHERE id = ?",
                        (
                            retenu_retard,
                            retenu_absence,
                            salaire_net,
                            cumulation,
                            existant[0],
                        ),
                    )
                mis_a_jour += 1
            else:
                cur2.execute(
                    "INSERT OR IGNORE INTO"
                    " evaluations_ponctualites"
                    " (matricule,"
                    " nom_prenom,"
                    " fonction,"
                    " salaire_base,"
                    " date,"
                    " retenu_minute_heure,"
                    " retenu_absence,"
                    " retenu_retard,"
                    " salaire_net,"
                    " cumulation_totale,"
                    " heure_entree_"
                    + jour_col
                    + ", heure_sortie_"
                    + jour_col
                    + ", minutes_"
                    + jour_col
                    + ")"
                    " VALUES (?, ?, ?, ?,"
                    " ?, ?, ?, ?, ?, ?,"
                    " ?, ?, ?)",
                    (
                        badge,
                        retenue[1] or "",
                        retenue[2] or "",
                        salaire_base,
                        date_eval,
                        taux,
                        retenu_absence,
                        retenu_retard,
                        salaire_net,
                        cumulation,
                        entree,
                        sortie,
                        travaille,
                    ),
                )
                crees += 1
    conn2.commit()
    conn2.close()
    return {
        "pointages_importes":
            importes,
        "pointages_terminal":
            len(pointages),
        "evaluations_creees":
            crees,
        "evaluations_mises_a_jour":
            mis_a_jour,
    }


# ============================================================
# MOBILE : PWA ENSEIGNANTS
# ============================================================

def _mobile_contexte(db, user):
    from models.teacher import Teacher, TeacherClass
    role = (user.role or "").lower()
    if role in ("administrateur", "super_admin", "admin"):
        ids = [c.id for c in db.query(Classroom).filter(Classroom.is_active.is_(True)).all()]
        return True, ids
    ens = db.query(Teacher).filter(Teacher.matricule == str(user.username).strip()).first()
    if not ens:
        raise HTTPException(status_code=403, detail="Acces reserve aux enseignants.")
    ids = {
        x.classe_id
        for x in db.query(TeacherClass).filter(TeacherClass.teacher_id == ens.id).all()
    }
    if ens.classe_id:
        ids.add(ens.classe_id)
    return False, sorted(ids)


def _mobile_classe_ok(db, user, classe_id):
    _, ids = _mobile_contexte(db, user)
    if classe_id not in ids:
        raise HTTPException(status_code=403, detail="Classe non autorisee.")


def _mobile_eleve_ok(db, user, student_id):
    s = db.query(Student).filter(Student.id == student_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Eleve introuvable.")
    _mobile_classe_ok(db, user, s.classe_id)
    return s


def _mobile_maternelle(c):
    t = ((c.nom or "") + " " + (c.niveau or "")).lower()
    return any(k in t for k in ("matern", "petite section", "moyenne section", "grande section"))


_MOBILE_ONGLETS = ["Notes", "Param\u00e9trage", "Aper\u00e7u"]
_MOBILE_MODULE = "Module mobile"


def _perm_norm(t):
    import unicodedata
    b = unicodedata.normalize("NFKD", str(t or ""))
    return "".join(c for c in b if not unicodedata.combining(c)).strip().lower()


def _est_admin_user(user):
    return (user.role or "").lower() in ("administrateur", "super_admin", "admin")


def _mobile_onglets(db, user):
    if _est_admin_user(user):
        return list(_MOBILE_ONGLETS)
    lignes = db.query(PermissionUtilisateur).filter(
        PermissionUtilisateur.user_id == user.id,
        PermissionUtilisateur.module == _MOBILE_MODULE,
    ).all()
    if not lignes:
        return list(_MOBILE_ONGLETS)
    ok = {_perm_norm(l.onglet) for l in lignes if l.peut_acceder}
    return [o for o in _MOBILE_ONGLETS if _perm_norm(o) in ok]


def _exige_mobile(onglet):
    def _dep(
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
    ):
        permis = {_perm_norm(o) for o in _mobile_onglets(db, current_user)}
        if _perm_norm(onglet) not in permis:
            raise HTTPException(status_code=403, detail="Acces non autorise : onglet " + onglet + ".")
    return _dep


def _exige_module(module):
    def _dep(
        db: Session = Depends(get_db),
        current_user: User = Depends(get_current_user),
    ):
        if _est_admin_user(current_user):
            return
        ok = db.query(PermissionUtilisateur).filter(
            PermissionUtilisateur.user_id == current_user.id,
            PermissionUtilisateur.module == module,
            PermissionUtilisateur.peut_acceder == True,
        ).first()
        if not ok:
            raise HTTPException(status_code=403, detail="Acces non autorise au module " + module + ".")
    return _dep


@app.get("/api/mobile/onglets")
def mobile_onglets_route(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _mobile_onglets(db, current_user)


@app.get("/api/mobile/me")
def mobile_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    admin, ids = _mobile_contexte(db, current_user)
    classes = []
    if ids:
        classes = (
            db.query(Classroom)
            .filter(Classroom.id.in_(ids))
            .order_by(Classroom.nom.asc())
            .all()
        )
    return {
        "username": current_user.username,
        "full_name": current_user.full_name,
        "role": current_user.role,
        "classes": [
            {"id": c.id, "nom": c.nom, "niveau": c.niveau, "maternelle": _mobile_maternelle(c)}
            for c in classes
        ],
    }


@app.get("/api/mobile/annees")
def mobile_annees(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        _SY = SchoolYear
    except NameError:
        from models.school_year import SchoolYear as _SY
    return [
        {"id": a.id, "libelle": a.libelle, "is_active": bool(a.is_active)}
        for a in db.query(_SY).order_by(_SY.libelle.desc()).all()
    ]


@app.get("/api/mobile/eleves")
def mobile_eleves(
    classe_id: int = Query(...),
    annee_id: int = Query(None),
    search: str = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _mobile_classe_ok(db, current_user, classe_id)
    q = db.query(Student).filter(
        Student.is_active.is_(True),
        Student.classe_id == classe_id,
    )
    if annee_id:
        q = q.filter(Student.school_year_id == annee_id)
    if search and search.strip():
        t = "%" + search.strip() + "%"
        q = q.filter(or_(
            Student.nom.ilike(t), Student.prenom.ilike(t), Student.matricule.ilike(t)
        ))
    out = []
    for s in q.order_by(Student.nom.asc(), Student.prenom.asc()).all():
        annee = ""
        try:
            annee = s.school_year.libelle if s.school_year else ""
        except Exception:
            pass
        out.append({
            "id": s.id, "matricule": s.matricule, "nom": s.nom, "prenom": s.prenom,
            "sexe": s.sexe, "classe_id": s.classe_id,
            "school_year_id": s.school_year_id, "annee": annee,
        })
    return out


@app.get("/api/mobile/classes/{classe_id}/matieres")
def mobile_matieres(
    classe_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _mobile_classe_ok(db, current_user, classe_id)
    brut = get_class_subjects(class_id=classe_id, mes_matieres=True, db=db, current_user=current_user)
    if isinstance(brut, dict):
        brut = brut.get("items", [])

    def g(o, *cles):
        for k in cles:
            v = o.get(k) if isinstance(o, dict) else getattr(o, k, None)
            if v not in (None, ""):
                return v
        return None

    def texte(v):
        if v is None or isinstance(v, str):
            return v or ""
        n = g(v, "nom", "full_name", "name") or ""
        p = g(v, "prenom") or ""
        return (str(n) + " " + str(p)).strip()

    res = []
    for r in brut:
        sub = g(r, "subject")
        nom = g(r, "subject_nom", "matiere", "subject_name", "libelle", "nom", "name") or g(sub, "nom")
        res.append({
            "matiere": nom or "",
            "enseignant": texte(g(r, "enseignant", "teacher", "teacher_name", "enseignant_nom")),
            "coefficient": g(r, "coefficient", "coef"),
        })
    return res



def _bi_table(db):
    from sqlalchemy import text as _t
    db.execute(_t(
        "CREATE TABLE IF NOT EXISTS bulletin_infos ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "student_id INTEGER NOT NULL, bimestre VARCHAR NOT NULL, "
        "absences VARCHAR, presences_possibles VARCHAR, "
        "observations_conseil VARCHAR, "
        "updated_at DATETIME DEFAULT CURRENT_TIMESTAMP, "
        "UNIQUE(student_id, bimestre))"
    ))
    cols = [r[1] for r in db.execute(_t("PRAGMA table_info(bulletin_infos)")).fetchall()]
    for c in ("felicitations", "encouragement", "avertissement"):
        if c not in cols:
            db.execute(_t("ALTER TABLE bulletin_infos ADD COLUMN %s INTEGER DEFAULT 0" % c))
    db.commit()


def _bi_lire(db, student_id, bimestre):
    from sqlalchemy import text as _t
    _bi_table(db)
    r = db.execute(_t(
        "SELECT absences, presences_possibles, observations_conseil, "
        "felicitations, encouragement, avertissement "
        "FROM bulletin_infos WHERE student_id=:s AND bimestre=:b"
    ), {"s": student_id, "b": bimestre}).first()
    if not r:
        return {"absences": "", "presences_possibles": "", "observations_conseil": "",
                "felicitations": False, "encouragement": False, "avertissement": False}
    return {
        "absences": r[0] or "",
        "presences_possibles": r[1] or "",
        "observations_conseil": r[2] or "",
        "felicitations": bool(r[3]),
        "encouragement": bool(r[4]),
        "avertissement": bool(r[5]),
    }


def _bi_ecrire(db, student_id, data):
    from sqlalchemy import text as _t
    _bi_table(db)
    bim = str(data.get("bimestre") or "").strip()
    if not bim:
        raise HTTPException(status_code=400, detail="Bimestre manquant.")
    db.execute(_t(
        "INSERT INTO bulletin_infos "
        "(student_id, bimestre, absences, presences_possibles, observations_conseil, "
        "felicitations, encouragement, avertissement, updated_at) "
        "VALUES (:s, :b, :a, :p, :o, :f, :e, :v, CURRENT_TIMESTAMP) "
        "ON CONFLICT(student_id, bimestre) DO UPDATE SET "
        "absences=excluded.absences, "
        "presences_possibles=excluded.presences_possibles, "
        "observations_conseil=excluded.observations_conseil, "
        "felicitations=excluded.felicitations, "
        "encouragement=excluded.encouragement, "
        "avertissement=excluded.avertissement, "
        "updated_at=CURRENT_TIMESTAMP"
    ), {
        "s": student_id, "b": bim,
        "a": str(data.get("absences") or "").strip(),
        "p": str(data.get("presences_possibles") or "").strip(),
        "o": str(data.get("observations_conseil") or "").strip(),
        "f": 1 if data.get("felicitations") else 0,
        "e": 1 if data.get("encouragement") else 0,
        "v": 1 if data.get("avertissement") else 0,
    })
    db.commit()
    return {"ok": True}


@app.get("/api/mobile/eleves/{student_id}/bulletin-infos", dependencies=[Depends(_exige_mobile("Param\u00e9trage"))])
def mobile_bulletin_infos_lire(
    student_id: int,
    bimestre: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _mobile_eleve_ok(db, current_user, student_id)
    return _bi_lire(db, student_id, bimestre)


@app.post("/api/mobile/eleves/{student_id}/bulletin-infos", dependencies=[Depends(_exige_mobile("Param\u00e9trage"))])
def mobile_bulletin_infos_enregistrer(
    student_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _mobile_eleve_ok(db, current_user, student_id)
    return _bi_ecrire(db, student_id, data)


@app.get("/api/bulletin-infos/{student_id}")
def bulletin_infos_bureau(
    student_id: int,
    bimestre: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _bi_lire(db, student_id, bimestre)


@app.post("/api/bulletin-infos/{student_id}")
def bulletin_infos_bureau_enregistrer(
    student_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return _bi_ecrire(db, student_id, data)


@app.get("/api/mobile/eleves/{student_id}/notes", dependencies=[Depends(_exige_mobile("Aper\u00e7u"))])
def mobile_notes_lire(
    student_id: int,
    bimestre: str = Query(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _mobile_eleve_ok(db, current_user, student_id)
    lignes = get_student_notes(student_id, bimestre, db, current_user)
    return [
        {
            "matiere": n.matiere, "note": n.note_sur_20,
            "coefficient": n.coefficient, "niveau": n.niveau_developpement,
        }
        for n in lignes
    ]


@app.post("/api/mobile/eleves/{student_id}/notes")
def mobile_notes_enregistrer(
    student_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _mobile_eleve_ok(db, current_user, student_id)
    for _n in data.get("notes", []):
        _v = _n.get("note")
        if _v is None or _v == "":
            continue
        try:
            _f = float(str(_v).replace(",", "."))
        except ValueError:
            raise _HTTPException(status_code=400, detail="Note invalide.")
        if _f > 10:
            raise _HTTPException(
                status_code=400,
                detail="La note ne peut pas être supérieure à 10 (" + str(_n.get("matiere", "")) + ").",
            )
    for n in data.get("notes", []):
        v = n.get("note")
        if v is not None:
            try:
                x = float(v)
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail="Note invalide.")
            if x < 0 or x > 20:
                raise HTTPException(status_code=400, detail="Note hors limites.")
    return save_student_notes(student_id, data, db, current_user)


def _monter_pwa_mobile():
    import sys
    from pathlib import Path
    from fastapi.staticfiles import StaticFiles
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).parent
    else:
        base = Path(__file__).parent
    dossier = base / "mobile"
    if dossier.is_dir():
        app.mount("/m", StaticFiles(directory=str(dossier), html=True), name="mobile")


_monter_pwa_mobile()



# --- Bulletin PDF pour le mobile (rendu client hors ecran) ---
from fastapi import Request as _Request, HTTPException as _HTTPException


@app.get("/api/mobile/eleves/{eleve_id}/bulletin.pdf", dependencies=[Depends(_exige_mobile("Aper\u00e7u"))])
def bulletin_pdf_mobile(
    eleve_id: int,
    bimestre: str,
    request: _Request,
    token: str = Depends(oauth2_scheme),
    current_user: User = Depends(get_current_user),
):
    import subprocess, sys, tempfile, shutil
    from pathlib import Path as _P
    from fastapi.responses import FileResponse as _FR
    from starlette.background import BackgroundTask

    script = _P(__file__).resolve().parent / "render_bulletin.py"
    tmp = tempfile.mkdtemp(prefix="bulletin_")
    out = str(_P(tmp) / f"bulletin_{eleve_id}.pdf")
    base = f"http://127.0.0.1:{request.url.port or 8000}"
    if getattr(sys, "frozen", False):
        _cmd = [str(_P(sys.executable).resolve().parent / "EnoumecoRender" / "EnoumecoRender.exe")]
        if not _P(_cmd[0]).exists():
            shutil.rmtree(tmp, ignore_errors=True)
            raise _HTTPException(status_code=500, detail="Module de rendu introuvable : " + _cmd[0])
    else:
        _cmd = [sys.executable, str(script)]
    try:
        r = subprocess.run(
            _cmd + ["--base", base, "--token", token,
             "--eleve", str(eleve_id), "--bimestre", bimestre, "--out", out],
            capture_output=True, text=True, timeout=120,
        )
    except subprocess.TimeoutExpired:
        shutil.rmtree(tmp, ignore_errors=True)
        raise _HTTPException(status_code=504, detail="Generation du bulletin trop longue.")
    if r.returncode != 0 or not _P(out).exists():
        shutil.rmtree(tmp, ignore_errors=True)
        raise _HTTPException(
            status_code=500,
            detail="Generation du bulletin impossible : " + (r.stderr or "")[-400:],
        )
    return _FR(
        out,
        media_type="application/pdf",
        filename=f"bulletin_{eleve_id}.pdf",
        background=BackgroundTask(shutil.rmtree, tmp, ignore_errors=True),
    )



# --- Devoirs scolaires : devoirs, interrogations et compositions ---
import datetime as _dtmod
from sqlalchemy import text as _sqltext
from fastapi import HTTPException as _HX

_DEVOIRS_TYPES = ("Devoir", "Interrogation", "Composition")
_devoirs_pret = {"ok": False}


def _devoirs_init(db):
    if _devoirs_pret["ok"]:
        return
    db.execute(_sqltext(
        "CREATE TABLE IF NOT EXISTS controles_scolaires ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, "
        "student_id INTEGER NOT NULL, "
        "matricule VARCHAR(20), "
        "school_year_id INTEGER, "
        "bimestre VARCHAR(50) NOT NULL, "
        "type_controle VARCHAR(30) NOT NULL, "
        "matiere VARCHAR(150) NOT NULL, "
        "note REAL NOT NULL, "
        "date_controle VARCHAR(10) NOT NULL, "
        "created_at VARCHAR(30), "
        "updated_at VARCHAR(30))"
    ))
    db.execute(_sqltext(
        "CREATE INDEX IF NOT EXISTS ix_controles_student ON controles_scolaires (student_id)"
    ))
    db.commit()
    _devoirs_pret["ok"] = True


def _devoirs_valider(data):
    try:
        student_id = int(data.get("student_id"))
    except (TypeError, ValueError):
        raise _HX(status_code=400, detail="\u00c9l\u00e8ve invalide.")
    type_c = str(data.get("type_controle") or "").strip()
    if type_c not in _DEVOIRS_TYPES:
        raise _HX(status_code=400, detail="Type de contr\u00f4le invalide.")
    matiere = str(data.get("matiere") or "").strip()
    if not matiere:
        raise _HX(status_code=400, detail="Mati\u00e8re obligatoire.")
    bimestre = str(data.get("bimestre") or "").strip()
    if not bimestre:
        raise _HX(status_code=400, detail="Bimestre obligatoire.")
    try:
        note = float(str(data.get("note")).replace(",", "."))
    except (TypeError, ValueError):
        raise _HX(status_code=400, detail="Note invalide.")
    if note < 0:
        raise _HX(status_code=400, detail="La note ne peut pas \u00eatre n\u00e9gative.")
    if note > 10:
        raise _HX(status_code=400, detail="La note ne peut pas \u00eatre sup\u00e9rieure \u00e0 10.")
    annee = data.get("school_year_id")
    try:
        annee = int(annee) if annee not in (None, "") else None
    except (TypeError, ValueError):
        raise _HX(status_code=400, detail="Ann\u00e9e scolaire invalide.")
    return {
        "student_id": student_id,
        "matricule": str(data.get("matricule") or "").strip(),
        "school_year_id": annee,
        "bimestre": bimestre,
        "type_controle": type_c,
        "matiere": matiere,
        "note": note,
    }


_DEVOIRS_COLS = (
    "id, student_id, matricule, school_year_id, bimestre, "
    "type_controle, matiere, note, date_controle"
)


@app.get("/api/devoirs/moyennes")
def devoirs_moyennes(
    student_id: int,
    bimestre: str,
    school_year_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from decimal import Decimal, ROUND_HALF_UP
    _devoirs_init(db)
    sql = "SELECT matiere, note FROM controles_scolaires WHERE student_id = :s AND bimestre = :b"
    params = {"s": student_id, "b": bimestre}
    if school_year_id is not None:
        sql += " AND school_year_id = :y"
        params["y"] = school_year_id
    groupes = {}
    for r in db.execute(_sqltext(sql), params).mappings().all():
        nom = str(r["matiere"] or "").strip()
        g = groupes.setdefault(nom.casefold(), {"matiere": nom, "notes": []})
        g["notes"].append(Decimal(str(r["note"])))
    sortie = []
    for g in groupes.values():
        moy = (sum(g["notes"], Decimal("0")) / len(g["notes"])).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        sortie.append({"matiere": g["matiere"], "moyenne": float(moy), "nb": len(g["notes"])})
    return sortie


@app.get("/api/devoirs", dependencies=[Depends(_exige_module("Devoirs Scolaires"))])
def devoirs_lister(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _devoirs_init(db)
    rows = db.execute(
        _sqltext(
            "SELECT " + _DEVOIRS_COLS + " FROM controles_scolaires "
            "WHERE student_id = :s ORDER BY matiere COLLATE NOCASE, school_year_id, bimestre, id"
        ),
        {"s": student_id},
    ).mappings().all()
    return [dict(r) for r in rows]


@app.post("/api/devoirs", dependencies=[Depends(_exige_module("Devoirs Scolaires"))])
def devoirs_creer(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _devoirs_init(db)
    v = _devoirs_valider(data)
    if not db.query(Student).filter(Student.id == v["student_id"]).first():
        raise _HX(status_code=404, detail="\u00c9l\u00e8ve introuvable.")
    maintenant = _dtmod.datetime.now().isoformat(timespec="seconds")
    res = db.execute(
        _sqltext(
            "INSERT INTO controles_scolaires (student_id, matricule, school_year_id, bimestre, "
            "type_controle, matiere, note, date_controle, created_at, updated_at) VALUES "
            "(:student_id, :matricule, :school_year_id, :bimestre, :type_controle, :matiere, "
            ":note, :date_controle, :now, :now)"
        ),
        dict(v, date_controle=_dtmod.date.today().isoformat(), now=maintenant),
    )
    db.commit()
    return {"id": res.lastrowid}


@app.put("/api/devoirs/{devoir_id}", dependencies=[Depends(_exige_module("Devoirs Scolaires"))])
def devoirs_modifier(
    devoir_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _devoirs_init(db)
    v = _devoirs_valider(data)
    existe = db.execute(
        _sqltext("SELECT id FROM controles_scolaires WHERE id = :i"), {"i": devoir_id}
    ).first()
    if not existe:
        raise _HX(status_code=404, detail="Note introuvable.")
    db.execute(
        _sqltext(
            "UPDATE controles_scolaires SET school_year_id = :school_year_id, bimestre = :bimestre, "
            "type_controle = :type_controle, matiere = :matiere, note = :note, updated_at = :now "
            "WHERE id = :i"
        ),
        dict(v, i=devoir_id, now=_dtmod.datetime.now().isoformat(timespec="seconds")),
    )
    db.commit()
    return {"id": devoir_id}


@app.delete("/api/devoirs/{devoir_id}", dependencies=[Depends(_exige_module("Devoirs Scolaires"))])
def devoirs_supprimer(
    devoir_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _devoirs_init(db)
    res = db.execute(
        _sqltext("DELETE FROM controles_scolaires WHERE id = :i"), {"i": devoir_id}
    )
    db.commit()
    if not res.rowcount:
        raise _HX(status_code=404, detail="Note introuvable.")
    return {"ok": True}



def _mobile_matieres_permises(db, current_user, classe_id):
    admin, _ids = _mobile_contexte(db, current_user)
    if admin:
        return None
    brut = get_class_subjects(class_id=classe_id, mes_matieres=True, db=db, current_user=current_user)
    if isinstance(brut, dict):
        brut = brut.get("items", [])
    noms = set()
    for r in brut:
        for cle in ("subject_nom", "matiere", "subject_name", "libelle", "nom", "name"):
            v = r.get(cle) if isinstance(r, dict) else getattr(r, cle, None)
            if v:
                noms.add(str(v).strip().casefold())
                break
    return noms


def _mobile_matiere_ok(db, current_user, student_id, matiere):
    st = db.query(Student).filter(Student.id == student_id).first()
    if not st:
        raise _HX(status_code=404, detail="Eleve introuvable.")
    permises = _mobile_matieres_permises(db, current_user, st.classe_id)
    if permises is None:
        return
    if str(matiere or "").strip().casefold() not in permises:
        raise _HX(status_code=403, detail="Matiere non assignee a votre compte.")


def _mobile_devoir_matiere(db, devoir_id):
    r = db.execute(
        _sqltext("SELECT matiere FROM controles_scolaires WHERE id = :i"), {"i": devoir_id}
    ).first()
    return r[0] if r else ""


@app.get("/api/mobile/devoirs", dependencies=[Depends(_exige_mobile("Notes"))])
def mobile_devoirs_lister(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    _mobile_eleve_ok(db, current_user, student_id)
    lignes = devoirs_lister(student_id, db, current_user)
    st = db.query(Student).filter(Student.id == student_id).first()
    permises = _mobile_matieres_permises(db, current_user, st.classe_id) if st else None
    if permises is not None:
        lignes = [l for l in lignes if str(l.get("matiere") or "").strip().casefold() in permises]
    return lignes


def _mobile_devoir_eleve(db, devoir_id):
    _devoirs_init(db)
    r = db.execute(
        _sqltext("SELECT student_id FROM controles_scolaires WHERE id = :i"),
        {"i": devoir_id},
    ).first()
    if not r:
        raise _HX(status_code=404, detail="Note introuvable.")
    return int(r[0])


@app.post("/api/mobile/devoirs", dependencies=[Depends(_exige_mobile("Notes"))])
def mobile_devoirs_creer(
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    try:
        sid = int(data.get("student_id"))
    except (TypeError, ValueError):
        raise _HX(status_code=400, detail="\u00c9l\u00e8ve invalide.")
    _mobile_eleve_ok(db, current_user, sid)
    _mobile_matiere_ok(db, current_user, sid, data.get("matiere"))
    return devoirs_creer(data, db, current_user)


@app.put("/api/mobile/devoirs/{devoir_id}", dependencies=[Depends(_exige_mobile("Notes"))])
def mobile_devoirs_modifier(
    devoir_id: int,
    data: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sid = _mobile_devoir_eleve(db, devoir_id)
    _mobile_eleve_ok(db, current_user, sid)
    _mobile_matiere_ok(db, current_user, sid, _mobile_devoir_matiere(db, devoir_id))
    _mobile_matiere_ok(db, current_user, sid, data.get("matiere"))
    return devoirs_modifier(devoir_id, dict(data, student_id=sid), db, current_user)


@app.delete("/api/mobile/devoirs/{devoir_id}", dependencies=[Depends(_exige_mobile("Notes"))])
def mobile_devoirs_supprimer(
    devoir_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sid = _mobile_devoir_eleve(db, devoir_id)
    _mobile_eleve_ok(db, current_user, sid)
    _mobile_matiere_ok(db, current_user, sid, _mobile_devoir_matiere(db, devoir_id))
    return devoirs_supprimer(devoir_id, db, current_user)


if __name__ == "__main__":
    import sys
    import uvicorn

    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=False,
    )



