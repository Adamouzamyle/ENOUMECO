# -*- coding: utf-8 -*-


from __future__ import annotations
import os
import re


from pathlib import Path
from typing import Any, Dict, List, Optional


from PySide6.QtCore import QThread, Qt, Signal, QSettings
from PySide6.QtGui import (
    QColor, QFont, QPixmap, QTextDocument,
    QPageSize,
)
from PySide6.QtPrintSupport import (
    QPrinter,
    QPrintPreviewDialog,
)
from PySide6.QtWidgets import (
    QFormLayout,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QProgressBar,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
    QGroupBox,
    QCheckBox,
    QComboBox,
)


from services.student_service import StudentService
# ============================================================
# THREAD DE CHARGEMENT
# ============================================================


def nombre_en_lettres(n):
    unites = ["zero", "un", "deux", "trois", "quatre", "cinq", "six",
              "sept", "huit", "neuf", "dix", "onze", "douze", "treize",
              "quatorze", "quinze", "seize", "dix-sept", "dix-huit",
              "dix-neuf"]
    dizaines = ["", "", "vingt", "trente", "quarante", "cinquante",
                "soixante", "soixante", "quatre-vingt", "quatre-vingt"]

    def centaine(x):
        if x < 20:
            return unites[x]
        if x < 100:
            d, u = divmod(x, 10)
            if d in (7, 8) and u == 0:
                return dizaines[d] + ("s" if d == 8 else "")
            if d in (7, 9):
                base = "soixante" if d == 7 else "quatre-vingt"
                return base + "-" + unites[10 + u]
            if u == 1 and d != 8:
                return dizaines[d] + "-et-un"
            return dizaines[d] + ("-" + unites[u] if u else "")
        c, r = divmod(x, 100)
        s = "cent" if c == 1 else unites[c] + " cent"
        if r == 0 and c > 1:
            s += "s"
        return s + (" " + centaine(r) if r else "")

    if n == 0:
        return "zero"
    parties = []
    for valeur, nom in ((10**9, "milliard"), (10**6, "million"),
                        (10**3, "mille")):
        q, n = divmod(n, valeur)
        if q:
            if nom == "mille":
                parties.append("mille" if q == 1 else centaine(q) + " mille")
            else:
                parties.append(centaine(q) + " " + nom +
                               ("s" if q > 1 else ""))
    if n:
        parties.append(centaine(n))
    return " ".join(parties)


class LoadStudentsThread(QThread):
    """Charge les élèves en arrière-plan."""


    finished = Signal(list)
    error = Signal(str)


    def __init__(
            self,
            student_service: StudentService,
            page: int = 1,
            limit: int = 100,
            search: Optional[str] = None,
            classe_id: Optional[int] = None,
            classe_ids: Optional[str] = None,
            school_year_id: Optional[int] = None,
            parent: Optional[QWidget] = None,
        ):
            super().__init__(parent)
            self.student_service = student_service
            self.page = page
            self.limit = limit
            self.search = search
            self.classe_id = classe_id
            self.classe_ids = classe_ids
            self.school_year_id = school_year_id
            self.has_more = False
            self.total = None


    def run(self):
        try:
            students = (
                self.student_service
                .get_all_students(
                    page=self.page,
                    limit=self.limit,
                    search=self.search,
                    classe_id=self.classe_id,
                    classe_ids=self.classe_ids,
                    school_year_id=self.school_year_id,
                )
            )
            self.has_more = len(students) == self.limit
            try:
                self.total = (
                    self.student_service
                    .get_students_count(
                        search=self.search,
                        classe_id=self.classe_id,
                        classe_ids=self.classe_ids,
                    )
                )
            except Exception:
                self.total = None


            if not isinstance(students, list):
                raise ValueError(
                    "La réponse des élèves doit tre une liste."
                )


            self.finished.emit(students)


        except Exception as error:
            self.error.emit(str(error))


# ============================================================
# FICHE LVE
# ============================================================


class StudentCardDialog(QDialog):
    """Affiche la fiche détaillée d'un élève."""


    def __init__(
        self,
        student: Dict[str, Any],
        api_client,
        parent: Optional[QWidget] = None,
        classes_autorisees: Optional[list] = None,
    ):
        super().__init__(parent)
        self.classes_autorisees = classes_autorisees


        self.student = student
        self.api_client = api_client

        from services.settings_service import SettingsService
        self.settings_service = SettingsService(self.api_client)


        self.setWindowTitle(
            "Fiche élève - ENOUMECO"
        )
        self.resize(950, 750)


        self.init_ui()


    def init_ui(self):
        self.setStyleSheet(
            """
            QDialog {
                background-color: #f5f7fb;
            }


            QFrame#card {
                background-color: white;
                border: 1px solid #d9dee8;
                border-radius: 12px;
            }


            QLabel {
                color: #000000;
            }


            QLabel#section {
                color: #000000;
                font-weight: bold;
                font-size: 15px;
            }


            QLabel#value {
                background-color: transparent;
                border: 1px solid #16a34a;
                border-radius: 6px;
                padding: 7px;
                min-width: 280px;
            }


            QPushButton {
                background-color: #000000;
                color: white;
                border-radius: 7px;
                padding: 9px 20px;
                font-weight: bold;
            }


            QPushButton:hover {
                background-color: #234d78;
            }
            """
        )


        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(
            20,
            20,
            20,
            20,
        )


        card = QFrame()
        self.card = card
        card.setObjectName("card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(
            25,
            25,
            25,
            25,
        )


        header = QHBoxLayout()


        left_column = QVBoxLayout()
        left_column.setAlignment(Qt.AlignTop)


        photo_label = QLabel()
        photo_label.setFixedSize(
            120,
            150,
        )
        photo_label.setAlignment(
            Qt.AlignCenter
        )
        photo_label.setStyleSheet(
            """
            QLabel {
                background-color: transparent;
                border: 1px solid #cbd5e1;
                border-radius: 8px;
            }
            """
        )


        photo = self.student.get("photo")


        if photo:
            self.load_photo(
                photo_label,
                photo,
            )
        else:
            photo_label.setText(
                "Aucune photo"
            )


        left_column.addWidget(photo_label)
        left_column.addSpacing(10)


        matricule = QLabel(
            str(
                self.student.get(
                    "matricule",
                    "",
                )
                or "Sans matricule"
            )
        )
        matricule.setFont(
            QFont(
                "Segoe UI",
                13,
                QFont.Bold,
            )
        )
        matricule.setAlignment(
            Qt.AlignCenter
        )
        matricule.setStyleSheet(
            """
            QLabel {
                color: #2563eb;
                padding: 8px 15px;
                background-color: #e6f0ff;
                border-radius: 6px;
            }
            """
        )


        left_column.addWidget(matricule)
        header.addLayout(left_column)


        header.addSpacing(80)


        center_layout = QVBoxLayout()
        center_layout.setAlignment(
            Qt.AlignCenter
        )


        title = QLabel("ENOUMECO")
        title.setFont(
            QFont(
                "Segoe UI",
                36,
                QFont.Bold,
            )
        )
        title.setStyleSheet(
            "color: #d4af37;"
            "background-color: transparent;"
            "border: 4px solid red;"
            "border-radius: 10px;"
            "padding: 8px 30px;"
        )
        title.setAlignment(
            Qt.AlignCenter
        )


        subtitle = QLabel(
            "FICHE INDIVIDUELLE DE L'LVE"
        )
        subtitle.setFont(
            QFont(
                "Segoe UI",
                16,
                QFont.Bold,
            )
        )
        subtitle.setStyleSheet(
            "color: #000000;"
            "background-color: transparent;"
            "border: 4px solid red;"
            "border-radius: 10px;"
            "padding: 6px 25px;"
        )
        subtitle.setAlignment(
            Qt.AlignCenter
        )


        center_layout.addWidget(title)
        center_layout.addWidget(subtitle)


        header.addLayout(center_layout)
        header.addStretch()


        logo_label = self.create_logo_label()
        header.addWidget(logo_label)


        card_layout.addLayout(header)

        body_layout = QHBoxLayout()
        body_layout.setSpacing(25)

        left_column_layout = QVBoxLayout()
        left_column_layout.setAlignment(Qt.AlignTop)

        self.import_progress = QProgressBar()
        self.import_progress.setMinimum(0)
        self.import_progress.setMaximum(100)
        self.import_progress.setValue(0)
        self.import_progress.setFormat(
            "Importation : 0 %"
        )
        self.import_progress.setVisible(False)
        left_column_layout.addWidget(self.import_progress)
        left_column_layout.addSpacing(20)


        section = QLabel(
            "Informations personnelles"
        )
        section.setObjectName("section")
        card_layout.addWidget(section)


        personal_grid = QGridLayout()


        self.add_field(
            personal_grid,
            0,
            "Nom",
            self.student.get("nom"),
        )
        self.add_field(
            personal_grid,
            1,
            "Prnom",
            self.student.get("prenom"),
        )
        self.add_field(
            personal_grid,
            2,
            "Date de naissance",
            self.format_date(
                self.student.get("date_naissance")
            ),
        )
        self.add_field(
            personal_grid,
            3,
            "Lieu de naissance",
            self.student.get("lieu_naissance"),
        )
        self.add_field(
            personal_grid,
            4,
            "Sexe",
            self.student.get("sexe"),
        )
        self.add_field(
            personal_grid,
            5,
            "Adresse",
            self.student.get("adresse"),
        )


        left_column_layout.addLayout(personal_grid)
        left_column_layout.addSpacing(15)


        section2 = QLabel(
            "Parents / responsables"
        )
        section2.setObjectName("section")
        card_layout.addWidget(section2)


        parents_grid = QGridLayout()


        self.add_field(
            parents_grid,
            0,
            "Nom et Prnom du Parent",
            self.student.get(
                "parent_full_name"
            ),
        )
        self.add_field(
            parents_grid,
            1,
            "Téléphone parent A",
            self.student.get(
                "telephone_parent_a"
            ),
        )
        self.add_field(
            parents_grid,
            2,
            "Téléphone parent B",
            self.student.get(
                "telephone_parent_b"
            ),
        )
        self.add_field(
            parents_grid,
            3,
            "WhatsApp parent",
            self.student.get(
                "whatsapp_parent"
            ),
        )


        left_column_layout.addLayout(parents_grid)
        left_column_layout.addSpacing(15)


        section3 = QLabel(
            "Informations scolaires"
        )
        section3.setObjectName("section")
        card_layout.addWidget(section3)


        school_grid = QGridLayout()


        self.add_field(
            school_grid,
            0,
            "établissement d'origine",
            self.student.get(
                "etablissement_origine"
            ),
        )
        self.add_field(
            school_grid,
            1,
            "Classe",
            self.get_class_name(),
        )
        self.add_field(
            school_grid,
            2,
            "Année scolaire",
            self.get_school_year_name(),
        )


        left_column_layout.addLayout(school_grid)
        left_column_layout.addSpacing(15)


        body_layout.addLayout(left_column_layout)

        months_panel = self.build_months_panel()
        body_layout.addWidget(months_panel, 1)

        card_layout.addLayout(body_layout)

        button_layout = QHBoxLayout()
        button_layout.addStretch()


        imprimer_button = QPushButton("Imprimer")
        imprimer_button.clicked.connect(self.imprimer_fiche)
        button_layout.addWidget(imprimer_button)

        close_button = QPushButton(
            "Fermer"
        )
        close_button.clicked.connect(
            self.accept
        )


        button_layout.addWidget(
            close_button
        )
        card_layout.addLayout(
            button_layout
        )


        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(
            QFrame.NoFrame
        )
        scroll.setWidget(card)


        main_layout.addWidget(scroll)


    def imprimer_fiche(self):
        """Imprime la fiche individuelle de l'eleve."""
        from PySide6.QtPrintSupport import QPrinter, QPrintDialog
        from PySide6.QtGui import QPainter
        from PySide6.QtCore import Qt
        printer = QPrinter(QPrinter.HighResolution)
        dialogue = QPrintDialog(printer, self)
        if dialogue.exec() == QPrintDialog.Accepted:
            cible = getattr(self, "card", self)
            pixmap = cible.grab()
            painter = QPainter(printer)
            cible_page = painter.viewport()
            pixmap_redim = pixmap.scaled(
                cible_page.size(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            painter.drawPixmap(0, 0, pixmap_redim)
            painter.end()

    def build_months_panel(self) -> QFrame:
        """Panneau des 10 mois scolaires (Septembre -> Juin)."""
        panel = QFrame()
        panel.setObjectName("card")
        panel.setMinimumWidth(280)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(8)

        titre = QLabel("Rsultats  Mois Scolaires")
        titre.setObjectName("section")
        titre.setAlignment(Qt.AlignCenter)
        layout.addWidget(titre)
        layout.addSpacing(10)

        self._months_labels = {}

        mode = str(
            self.student.get("mode_paiement") or "Normal"
        ).strip().lower()

        if mode == "boursier":
            paid = {
                "septembre", "octobre", "novembre", "decembre",
                "janvier", "fevrier", "mars", "avril",
                "mai", "juin",
            }
        else:
            paid = self._get_paid_months()
        # Charger les avancements (pour afficher le montant)
        try:
            data_av = self.settings_service.get_student_payments(
                student_id=self.student.get("id")
            )
            if isinstance(data_av, dict):
                data_av = (
                    data_av.get("results")
                    or data_av.get("items")
                    or []
                )
            avancements = {
                self._normaliser_mois(p.get("mois") or ""):
                float(p.get("montant") or 0)
                for p in (
                    data_av if isinstance(data_av, list) else []
                )
                if isinstance(p, dict)
                and str(p.get("mode_paiement") or "") == "Avancement"
            }
        except Exception:
            avancements = {}

        mode = str(
            self.student.get("mode_paiement") or "Normal"
        ).strip().lower()
        boursier = (mode == "boursier")

        for mois in (
            "Septembre", "Octobre", "Novembre", "Décembre",
            "Janvier", "Février", "Mars", "Avril",
            "Mai", "Juin",
        ):
            ligne = QHBoxLayout()
            ligne.setSpacing(8)

            label = QLabel(mois)
            label.setAlignment(Qt.AlignCenter)
            label.setFixedHeight(34)

            statut_label = QLabel()
            statut_label.setAlignment(Qt.AlignCenter)
            statut_label.setFixedHeight(34)
            statut_label.setFixedWidth(90)

            if boursier:
                label.setStyleSheet(
                    "background-color: #dcfce7;"
                    "color: #166534;"
                    "border: 1px solid #86efac;"
                    "border-radius: 6px;"
                    "font-weight: bold;"
                )
                statut_label.setText("Boursier")
                statut_label.setStyleSheet(
                    "color: #166534;"
                    "font-weight: bold;"
                )
            elif self._normaliser_mois(mois) in avancements:
                label.setStyleSheet(
                    "background-color: #dbeafe;"
                    "color: #1d4ed8;"
                    "border: 1px solid #93c5fd;"
                    "border-radius: 6px;"
                    "font-weight: bold;"
                )
                statut_label.setText(
                    f"{avancements[self._normaliser_mois(mois)]:,.0f} KMF"
                    .replace(",", " ")
                )
                statut_label.setStyleSheet(
                    "color: #1d4ed8;"
                    "font-weight: bold;"
                )
            elif self._normaliser_mois(mois) in paid:
                label.setStyleSheet(
                    "background-color: #dcfce7;"
                    "color: #166534;"
                    "border: 1px solid #86efac;"
                    "border-radius: 6px;"
                    "font-weight: bold;"
                )
                statut_label.setText("Payé")
                statut_label.setStyleSheet(
                    "color: #166534;"
                    "font-weight: bold;"
                )
            else:
                label.setStyleSheet(
                    "background-color: #fee2e2;"
                    "color: #991b1b;"
                    "border: 1px solid #fca5a5;"
                    "border-radius: 6px;"
                    "font-weight: bold;"
                )
                statut_label.setText("Non payé")
                statut_label.setStyleSheet(
                    "color: #991b1b;"
                )

            self._months_labels[mois] = label

            ligne.addWidget(label, 1)
            ligne.addWidget(statut_label)
            layout.addLayout(ligne)

        # ----- Montant Total Payé -----
        if boursier:
            nb_mois_verts = 10
        else:
            nb_mois_verts = len(
                paid - set(avancements.keys())
            )

        # Montant Mensuel final (mme calcul que le reçu)
        parent = self.parent()
        if parent is not None and hasattr(parent, "_ecolage_eleve"):
            montant_unitaire = parent._ecolage_eleve(self.student)
        else:
            montant_unitaire = 0.0
        total = (
            montant_unitaire * nb_mois_verts
            + sum(avancements.values())
        )

        layout.addSpacing(15)

        total_label = QLabel(
            "Montant Total Payé : "
            + f"{total:,.0f}".replace(",", " ")
            + " KMF"
        )
        total_label.setAlignment(Qt.AlignCenter)
        total_label.setStyleSheet(
            "border: 2pt solid #17365d;"
            "border-radius: 8px;"
            "padding: 10px;"
            "font-weight: bold;"
            "font-size: 15px;"
            "color: #000000;"
            "background-color: #f8fafc;"
        )
        layout.addWidget(total_label)

        layout.addStretch()
        return panel

    @staticmethod
    def _normaliser_mois(texte: str) -> str:
        """Retire les accents et met en minuscules."""
        import unicodedata

        texte = str(texte or "").lower()
        texte = unicodedata.normalize(
            "NFD", texte
        )
        texte = "".join(
            c for c in texte
            if unicodedata.category(c) != "Mn"
        )
        return texte

    def _get_paid_months(self) -> set:
        """Rcupre les mois payés via SettingsService
        (mme source que le formulaire Paiement)."""
        student_id = self.student.get("id")
        annee_id = self.student.get("school_year_id")

        if not student_id:
            return set()

        try:
            paiements = self.settings_service.get_student_payments(
                student_id, annee_id
            )
        except Exception:
            return set()

        payes = set()
        for paiement in paiements:
            if isinstance(paiement, dict) and paiement.get("mois"):
                payes.add(
                    self._normaliser_mois(paiement.get("mois"))
                )

        return payes

    @staticmethod
    def create_logo_label() -> QLabel:
        label = QLabel()
        label.setFixedSize(
            110,
            110,
        )
        label.setAlignment(
            Qt.AlignCenter
        )


        current_file = Path(__file__).resolve()
        logo_path = (
            current_file.parent.parent
            / "assets"
            / "images"
            / "logo_enoumeco_transparent.png"
        )


        label.setStyleSheet(
            "background-color: transparent;"
        )

        if not logo_path.is_file():
            label.setText("📷")
            label.setStyleSheet(
                "font-size: 55px;"
                "background-color: transparent;"
            )
            return label


        pixmap = QPixmap(str(logo_path))


        if pixmap.isNull():
            label.setText("📷")
            label.setStyleSheet(
                "font-size: 55px;"
            )
            return label


        label.setPixmap(
            pixmap.scaled(
                110,
                110,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )


        return label


    def get_class_name(self) -> str:
        classe = self.student.get("classe")


        if isinstance(classe, dict):
            name = classe.get("nom")


            if name:
                return str(name)


        if isinstance(classe, str) and classe.strip():
            return classe


        classe_name = self.student.get(
            "classe_nom"
        )


        if classe_name:
            return str(classe_name)


        classe_id = self.student.get(
            "classe_id"
        )


        if classe_id:
            return f"Classe #{classe_id}"


        return "Non renseignée"


    def get_school_year_name(self) -> str:
        school_year = self.student.get(
            "school_year"
        )


        if isinstance(school_year, dict):
            label = school_year.get(
                "libelle"
            )


            if label:
                return str(label)


        if (
            isinstance(school_year, str)
            and school_year.strip()
        ):
            return school_year


        school_year_label = self.student.get(
            "school_year_libelle"
        )


        if school_year_label:
            return str(
                school_year_label
            )


        school_year_id = self.student.get(
            "school_year_id"
        )


        if school_year_id:
            return f"Année #{school_year_id}"


        return "Non renseignée"


    @staticmethod
    def add_field(
        layout,
        row: int,
        label: str,
        value: Any,
    ):
        title = QLabel(label + " :")
        title.setFixedWidth(170)
        title.setAlignment(
            Qt.AlignLeft | Qt.AlignVCenter
        )
        title.setStyleSheet(
            "font-weight: bold; color: #1e40af;"
            "background-color: transparent;"
        )


        displayed_value = (
            str(value)
            if value not in (None, "")
            else "Non renseigné"
        )


        value_label = QLabel(
            displayed_value
        )
        value_label.setObjectName("value")
        value_label.setWordWrap(True)
        value_label.setFixedWidth(320)


        layout.addWidget(
            title,
            row,
            0,
        )
        layout.addWidget(
            value_label,
            row,
            1,
        )
        layout.setColumnStretch(
            1,
            1,
        )


    def build_photo_url(
        self,
        photo_path: Any,
    ) -> Optional[str]:
        if not photo_path:
            return None


        path = str(photo_path)


        if (
            path.startswith("http://")
            or path.startswith("https://")
        ):
            return path


        base_url = (
            self.api_client.base_url.rstrip("/")
        )


        if path.startswith("/"):
            return base_url + path


        if path.startswith("uploads/"):
            return base_url + "/" + path


        return (
            base_url
            + "/uploads/students/"
            + Path(path).name
        )


    def load_photo(
        self,
        label: QLabel,
        photo_path: Any,
    ):
        try:
            url = self.build_photo_url(
                photo_path
            )


            if not url:
                label.setText(
                    "Photo indisponible"
                )
                return


            response = (
                self.api_client.client.get(url)
            )


            if response.status_code != 200:
                label.setText(
                    "Photo indisponible"
                )
                return


            pixmap = QPixmap()


            if not pixmap.loadFromData(
                response.content
            ):
                label.setText(
                    "Photo invalide"
                )
                return


            label.setPixmap(
                pixmap.scaled(
                    label.size(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
            )


        except Exception:
            label.setText(
                "Photo indisponible"
            )


    @staticmethod
    def format_date(value: Any) -> str:
        if not value:
            return ""


        # value est attendu au format "YYYY-MM-DD"
        text = str(value)[:10]
        try:
            parts = text.split("-")
            if len(parts) == 3:
                return f"{parts[2]}/{parts[1]}/{parts[0]}"
        except Exception:
            pass
        return text


# ============================================================
# LISTE DES LVES
# ============================================================


def montant_en_lettres(montant: float) -> str:
    """Convertit un montant entier en lettres (franais)."""
    unites = [
        "zro", "un", "deux", "trois", "quatre", "cinq",
        "six", "sept", "huit", "neuf", "dix", "onze",
        "douze", "treize", "quatorze", "quinze", "seize",
        "dix-sept", "dix-huit", "dix-neuf",
    ]
    dizaines = [
        "", "", "vingt", "trente", "quarante", "cinquante",
        "soixante", "soixante", "quatre-vingt", "quatre-vingt",
    ]

    def deux_chiffres(n):
        if n < 20:
            return unites[n]
        d, u = divmod(n, 10)
        if d in (7, 9):
            base = dizaines[d]
            return base + "-" + unites[10 + u]
        if u == 1 and d not in (8,):
            return dizaines[d] + "-et-un"
        if u == 0:
            return dizaines[d] + ("s" if d == 8 else "")
        return dizaines[d] + "-" + unites[u]

    def trois_chiffres(n):
        c, r = divmod(n, 100)
        if c == 0:
            return deux_chiffres(r)
        prefixe = "cent" if c == 1 else unites[c] + " cent"
        if r == 0:
            return prefixe + ("s" if c > 1 else "")
        return prefixe + " " + deux_chiffres(r)

    n = int(round(montant))
    if n == 0:
        return "zro franc comorien"

    millions, reste = divmod(n, 1_000_000)
    milliers, unites_part = divmod(reste, 1000)

    parties = []
    if millions:
        parties.append(
            "un million" if millions == 1
            else trois_chiffres(millions) + " millions"
        )
    if milliers:
        parties.append(
            "mille" if milliers == 1
            else trois_chiffres(milliers) + " mille"
        )
    if unites_part:
        parties.append(trois_chiffres(unites_part))

    return " ".join(parties) + " francs comoriens"


def _nom_utilisateur_connecte(widget):
    """NOM UTILISATEUR CONNECTE
    Retourne le nom de l'utilisateur connect
    depuis la fenêtre principale."""
    # PROPRIETE APPLIQUEE
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is not None:
        nom = app.property("utilisateur_connecte")
        if nom:
            return str(nom)
    return ""


class EtatPaiementsDialog(QDialog):
    """Etat global des paiements : filtre par date, total et export PDF."""

    COLONNES = [
        "Matricule",
        "Nom et Prénom",
        "Année scolaire",
        "Classe",
        "Mois payés",
        "Mois avancé",
        "Remise",
        "R\u00e9gularisation",
        "Montant payé",
        "Date de paiement",
    ]

    def __init__(self, parent, paiements, eleves, settings_service):
        super().__init__(parent)
        from PySide6.QtWidgets import (
            QLabel, QDateEdit, QPushButton, QTableWidget,
            QTableWidgetItem, QVBoxLayout, QHBoxLayout, QHeaderView,
        )
        from PySide6.QtCore import QDate
        self.setWindowTitle("Etat de paiement")
        self.resize(1100, 620)
        self.settings_service = settings_service
        self.paiements = [p for p in (paiements or []) if isinstance(p, dict)]
        self.eleves = {}
        for e in (eleves or []):
            if isinstance(e, dict) and e.get("id") is not None:
                try:
                    self.eleves[int(e.get("id"))] = e
                except (TypeError, ValueError):
                    continue
        self._filtre_actif = False
        self._dernieres_lignes = list(self.paiements)

        layout = QVBoxLayout(self)
        filtres = QHBoxLayout()
        filtres.addWidget(QLabel("Date :"))
        self.date_filtre = QDateEdit(QDate.currentDate())
        self.date_filtre.setCalendarPopup(True)
        self.date_filtre.setDisplayFormat("dd/MM/yyyy")
        filtres.addWidget(self.date_filtre)
        btn_filtrer = QPushButton("Filtrer")
        btn_filtrer.clicked.connect(self._appliquer_filtre)
        btn_reset = QPushButton("Toutes les dates")
        btn_reset.clicked.connect(self._reinitialiser)
        filtres.addWidget(btn_filtrer)
        filtres.addWidget(btn_reset)
        filtres.addStretch()
        layout.addLayout(filtres)
        self.table = QTableWidget(0, len(self.COLONNES))
        self.table.setHorizontalHeaderLabels(self.COLONNES)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.itemSelectionChanged.connect(self._maj_bouton_supprimer)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setColumnWidth(8, 130)
        self.table.setColumnWidth(9, 120)
        layout.addWidget(self.table)

        bas = QHBoxLayout()
        self.lbl_total = QLabel("Montant Total : 0 KMF")
        self.lbl_total.setStyleSheet("font-weight:bold;font-size:15px;color:#0B4EA2;")
        bas.addWidget(self.lbl_total)
        bas.addStretch()
        self.btn_supprimer = QPushButton("🗑 Supprimer")
        self.btn_supprimer.setEnabled(False)
        self.btn_supprimer.clicked.connect(self._supprimer_selection)
        bas.addWidget(self.btn_supprimer)
        btn_pdf = QPushButton("📄 Exporter en PDF")
        btn_pdf.clicked.connect(self._exporter_pdf)
        bas.addWidget(btn_pdf)
        btn_fermer = QPushButton("Fermer")
        btn_fermer.clicked.connect(self.reject)
        bas.addWidget(btn_fermer)
        layout.addLayout(bas)
        self._remplir(self.paiements)

    def _infos_eleve(self, paiement):
        try:
            eleve = self.eleves.get(int(paiement.get("student_id") or 0), {})
        except (TypeError, ValueError):
            eleve = {}
        if not eleve:
            for cle in ("student", "eleve", "etudiant"):
                valeur = paiement.get(cle)
                if isinstance(valeur, dict):
                    eleve = valeur
                    break

        def _texte(valeur):
            if isinstance(valeur, dict):
                return str(valeur.get("nom") or valeur.get("libelle") or valeur.get("name") or "")
            return str(valeur or "")

        source = eleve if eleve else paiement
        matricule = str(source.get("matricule") or paiement.get("matricule") or "")
        nom = str(source.get("nom") or paiement.get("nom") or "")
        prenom = str(source.get("prenom") or paiement.get("prenom") or "")
        nom_complet = ((nom + " " + prenom).strip()
                       or str(source.get("nom_complet") or "")
                       or str(paiement.get("nom_complet") or ""))
        annee = (_texte(source.get("annee")) or _texte(source.get("annee_libelle"))
                 or _texte(source.get("school_year")) or _texte(paiement.get("annee"))
                 or _texte(paiement.get("annee_scolaire")))
        classe = (_texte(source.get("classe")) or _texte(source.get("classe_nom"))
                  or _texte(source.get("classe_libelle")) or _texte(paiement.get("classe")))
        return matricule, nom_complet, annee, classe
    def _format_montant(self, valeur):
        try:
            montant = float(valeur or 0)
        except (TypeError, ValueError):
            montant = 0.0
        return f"{montant:,.0f} KMF".replace(",", " ")

    def _date_affichee(self, valeur):
        texte = str(valeur or "")
        try:
            annee, mois, jour = texte[:10].split("-")
            return f"{jour}/{mois}/{annee}"
        except ValueError:
            return texte

    def _lignes_filtrees(self):
        if not self._filtre_actif:
            return list(self.paiements)
        date_cible = self.date_filtre.date().toString("yyyy-MM-dd")
        resultat = []
        for paiement in self.paiements:
            date = str(
                paiement.get("date_paiement")
                or paiement.get("date")
                or paiement.get("created_at")
                or ""
            )[:10]
            if date == date_cible:
                resultat.append(paiement)
        return resultat

    def _grouper(self, paiements):
        groupes = {}
        ordre = []
        for paiement in paiements:
            try:
                eleve_id = int(paiement.get("student_id") or 0)
            except (TypeError, ValueError):
                eleve_id = 0
            date = str(
                paiement.get("date_paiement")
                or paiement.get("date")
                or paiement.get("created_at")
                or ""
            )[:10]
            cle = (eleve_id, date)
            if cle not in groupes:
                groupes[cle] = {
                    "student_id": eleve_id,
                    "date": date,
                    "mois": [],
                    "mois_avances": [],
                    "montant": 0.0,
                    "montant_avance": 0.0,
                    "remise": 0.0,
                    "regularisation": 0.0,
                    "paiements": [],
                }
                ordre.append(cle)
            groupe = groupes[cle]
            mois = str(paiement.get("mois") or "").strip()
            mode = str(paiement.get("mode_paiement") or "")
            if mode == "Avancement":
                if mois and mois not in groupe["mois_avances"]:
                    groupe["mois_avances"].append(mois)
                try:
                    groupe["montant_avance"] += float(paiement.get("montant") or 0)
                except (TypeError, ValueError):
                    pass
            else:
                if mois and mois not in groupe["mois"]:
                    groupe["mois"].append(mois)
                try:
                    groupe["montant"] += float(paiement.get("montant") or 0)
                except (TypeError, ValueError):
                    pass
            try:
                remise = float(paiement.get("remise") or 0)
            except (TypeError, ValueError):
                remise = 0.0
            if remise > groupe["remise"]:
                groupe["remise"] = remise
            try:
                groupe["regularisation"] += float(
                    paiement.get("regularisation") or 0
                )
            except (TypeError, ValueError):
                pass
            groupe["paiements"].append(paiement)
        return [groupes[cle] for cle in ordre]

    def _texte_mois_avance(self, groupe):
        mois = ", ".join(groupe.get("mois_avances") or [])
        montant = float(groupe.get("montant_avance") or 0)
        if not mois and montant <= 0:
            return "—"
        if mois:
            return mois + " (" + self._format_montant(montant) + ")"
        return self._format_montant(montant)

    def _montant_net(self, groupe):
        montant = float(groupe.get("montant") or 0)
        avance = float(groupe.get("montant_avance") or 0)
        remise = float(groupe.get("remise") or 0)
        return max(montant + avance - remise, 0)

    def _texte_remise(self, groupe):
        remise = float(groupe.get("remise") or 0)
        return self._format_montant(remise) if remise > 0 else "—"

    def _texte_regularisation(self, groupe):
        regularisation = float(
            groupe.get("regularisation") or 0
        )
        return (
            self._format_montant(regularisation)
            if regularisation > 0 else "\u2014"
        )

    def _remplir(self, paiements):
        self.table.setRowCount(0)
        groupes = self._grouper(paiements)
        total = 0.0
        for groupe in groupes:
            ligne = self.table.rowCount()
            self.table.insertRow(ligne)
            matricule, nom, annee, classe = self._infos_eleve(groupe)
            total += self._montant_net(groupe)
            valeurs = [
                matricule,
                nom,
                annee,
                classe,
                ", ".join(groupe.get("mois") or []),
                self._texte_mois_avance(groupe),
                self._texte_remise(groupe),
                self._texte_regularisation(groupe),
                self._format_montant(self._montant_net(groupe)),
                self._date_affichee(groupe.get("date")),
            ]
            for colonne, valeur in enumerate(valeurs):
                self.table.setItem(ligne, colonne, QTableWidgetItem(valeur))
        self.lbl_total.setText("Montant Total : " + self._format_montant(total))
        self._dernieres_lignes = list(paiements)
        self._lignes_affichees = groupes
        self.btn_supprimer.setEnabled(False)
    def _appliquer_filtre(self):
        self._filtre_actif = True
        self._remplir(self._lignes_filtrees())

    def _reinitialiser(self):
        self._filtre_actif = False
        self._remplir(self.paiements)

    def _maj_bouton_supprimer(self):
        self.btn_supprimer.setEnabled(self.table.currentRow() >= 0)

    def _supprimer_selection(self):
        from PySide6.QtWidgets import QMessageBox
        ligne = self.table.currentRow()
        if ligne < 0 or ligne >= len(getattr(self, "_lignes_affichees", [])):
            QMessageBox.information(self, "Information", "Sélectionnez un paiement à supprimer.")
            return
        groupe = self._lignes_affichees[ligne]
        paiements = groupe.get("paiements") or []
        mois = ", ".join(groupe.get("mois") or [])
        message = "Supprimer ce paiement ?"
        if mois:
            message += f"\nMois concernés : {mois}"
        reponse = QMessageBox.question(
            self, "Confirmation", message,
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return
        for paiement in paiements:
            try:
                self.settings_service.delete_student_payment(
                    paiement.get("student_id"),
                    paiement.get("school_year_id"),
                    paiement.get("mois"),
                )
            except Exception as exc:
                QMessageBox.warning(self, "Erreur", str(exc))
                return
        ids = {id(p) for p in paiements}
        self.paiements = [p for p in self.paiements if id(p) not in ids]
        self._remplir(self._lignes_filtrees() if self._filtre_actif else self.paiements)
    def _exporter_pdf(self):
        from html import escape
        from PySide6.QtWidgets import QFileDialog, QMessageBox
        from PySide6.QtGui import QTextDocument, QPageSize, QPageLayout
        from PySide6.QtPrintSupport import QPrinter
        from PySide6.QtCore import QSizeF

        chemin, _ = QFileDialog.getSaveFileName(
            self, "Exporter l'état de paiement",
            "etat_paiements des \u00e9colages.pdf", "Fichiers PDF (*.pdf)",
        )
        if not chemin:
            return
        if not chemin.lower().endswith(".pdf"):
            chemin += ".pdf"

        lignes = list(self._dernieres_lignes)
        groupes = self._grouper(lignes)
        total = 0.0
        html = [
            '<html><head><meta charset="utf-8"><style>',
            'body{font-family:Arial;font-size:11px;}',
            'h2{color:#0B4EA2;}',
            'table{border-collapse:collapse;width:100%;}',
            'th,td{border:1px solid #999;padding:5px;font-size:10px;}',
            'th{background:#e8eef7;text-align:left;}',
            '</style></head><body>',
            '<h2>Etat de paiement</h2>',
        ]

        if self._filtre_actif:
            html.append(
                "<p>Date : "
                + self.date_filtre.date().toString("dd/MM/yyyy")
                + "</p>"
            )
        else:
            html.append("<p>Toutes les dates</p>")

        html.append(
            "<table><tr>"
            "<th>Matricule</th><th>Nom et Prénom</th><th>Année</th>"
            "<th>Classe</th><th>Mois payés</th><th>Mois avancé</th>"
            "<th>Remise</th><th>R\u00e9gularisation</th><th>Montant payé</th><th>Date</th></tr>"
        )

        for groupe in groupes:
            matricule, nom, annee, classe = self._infos_eleve(groupe)
            total += self._montant_net(groupe)
            html.append(
                "<tr><td>" + escape(str(matricule))
                + "</td><td>" + escape(str(nom))
                + "</td><td>" + escape(str(annee))
                + "</td><td>" + escape(str(classe))
                + "</td><td>" + escape(", ".join(groupe.get("mois") or []))
                + "</td><td>" + escape(self._texte_mois_avance(groupe))
                + "</td><td>" + escape(self._texte_remise(groupe))
                + "</td><td>" + escape(self._texte_regularisation(groupe))
                + "</td><td>" + escape(self._format_montant(self._montant_net(groupe)))
                + "</td><td>" + escape(self._date_affichee(groupe.get("date")))
                + "</td></tr>"
            )

        if not groupes:
            html.append(
                '<tr><td colspan="10" style="text-align:center;">'
                'Aucun paiement à afficher</td></tr>'
            )

        html.append(
            '<tr><td colspan="7" style="text-align:right;font-weight:bold;">'
            'Montant Total</td><td style="font-weight:bold;">'
            + escape(self._format_montant(total))
            + '</td><td></td><td></td></tr></table></body></html>'
        )

        try:
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(chemin)
            printer.setPageSize(QPageSize(QPageSize.A4))
            printer.setPageOrientation(QPageLayout.Landscape)

            document = QTextDocument()
            document.setHtml("".join(html))
            document.setPageSize(
                QSizeF(printer.pageRect(QPrinter.Point).size())
            )
            document.print_(printer)
            QMessageBox.information(self, "Export PDF", "PDF exporté :\n" + chemin)
        except Exception as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
class HistoriquePaiementsDialog(QDialog):
    """Historique des paiements : une ligne par date."""

    def __init__(self, parent, paiements):
        super().__init__(parent)
        from PySide6.QtWidgets import QLabel
        from PySide6.QtCore import Qt
        self.setWindowTitle("Historique des paiements")
        self.resize(780, 420)
        self.paiements = [
            p for p in (paiements or []) if isinstance(p, dict)
        ]
        groupes = {}
        for p in self.paiements:
            date = str(p.get("date_paiement") or "Sans date")
            groupes.setdefault(date, []).append(p)
        dates = sorted(groupes.keys())
        layout = QVBoxLayout(self)
        boutons = QHBoxLayout()
        self.btn_supprimer = QPushButton(
            "🗑 Supprimer la date sélectionnée"
        )
        self.btn_supprimer.clicked.connect(
            self._supprimer_date
        )
        boutons.addWidget(self.btn_supprimer)
        boutons.addStretch()
        layout.addLayout(boutons)
        self.table = QTableWidget(len(dates), 6)
        self.table.setHorizontalHeaderLabels(
            [
                "Date", "Mois", "Montant",
                "Remise", "Régularisation",
                "Montant total payé",
            ]
        )
        self.table.setColumnWidth(0, 110)
        self.table.setColumnWidth(1, 260)
        self.table.setColumnWidth(2, 100)
        self.table.setColumnWidth(3, 90)
        self.table.setColumnWidth(4, 120)
        self.table.setColumnWidth(5, 140)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        self.table.itemSelectionChanged.connect(self._maj_bouton_supprimer)
        for r, date in enumerate(dates):
            recs = groupes[date]
            morceaux = []
            for p in recs:
                mois = str(p.get("mois") or "")
                mode = str(p.get("mode_paiement") or "")
                if mode == "Avancement":
                    couleur = "#2563eb"
                elif mode == "Régularisation":
                    couleur = "#b45309"
                else:
                    couleur = "#166534"
                morceaux.append(
                    '<span style="color:' + couleur
                    + '; font-weight:bold;">' + mois + "</span>"
                )
            lbl_mois = QLabel(", ".join(morceaux))
            lbl_mois.setTextFormat(Qt.RichText)
            remise = max(
                float(p.get("remise") or 0) for p in recs
            )
            regularisation = sum(
                float(p.get("regularisation") or 0)
                for p in recs
            )
            montant = sum(
                float(p.get("montant") or 0) for p in recs
            )
            try:
                annee, mois_num, jour = date.split("-")
                date_affichee = f"{jour}/{mois_num}/{annee}"
            except ValueError:
                date_affichee = date
            item_date = QTableWidgetItem(date_affichee)
            item_date.setData(Qt.UserRole, date)
            self.table.setItem(r, 0, item_date)
            self.table.setCellWidget(r, 1, lbl_mois)
            if regularisation > 0:
                montant_net = regularisation
            else:
                montant_net = max(montant - remise, 0)
            self.table.setItem(
                r, 2,
                QTableWidgetItem(
                    f"{montant:,.0f} KMF".replace(",", " ")
                ),
            )
            self.table.setItem(
                r, 3,
                QTableWidgetItem(
                    f"{remise:,.0f} KMF".replace(",", " ")
                ),
            )
            self.table.setItem(
                r, 4,
                QTableWidgetItem(
                    f"{regularisation:,.0f} KMF".replace(
                        ",", " "
                    )
                ),
            )
            self.table.setItem(
                r, 5,
                QTableWidgetItem(
                    f"{montant_net:,.0f} KMF".replace(
                        ",", " "
                    )
                ),
            )
        self.table.itemDoubleClicked.connect(self._ouvrir_recu)
        layout.addWidget(self.table)
        btn = QPushButton("Fermer")
        btn.clicked.connect(self.reject)
        layout.addWidget(btn)

    def _maj_bouton_supprimer(self):
        self.btn_supprimer.setEnabled(bool(self.table.selectedItems()))

    def _supprimer_date(self):
        """Supprime les paiements de la date selectionnee."""
        from PySide6.QtWidgets import QMessageBox
        ligne = self.table.currentRow()
        if ligne < 0:
            QMessageBox.warning(
                self, "Information",
                "Sélectionnez d'abord une date.",
            )
            return
        item_date = self.table.item(ligne, 0)
        date = (
            item_date.data(Qt.UserRole) or item_date.text()
        )
        recs = [
            p for p in self.paiements
            if str(p.get("date_paiement") or "Sans date") == date
        ]
        if not recs:
            return
        reponse = QMessageBox.question(
            self, "Confirmer",
            f"Supprimer les paiements du {date} ?",
        )
        if reponse != QMessageBox.Yes:
            return
        try:
            for p in recs:
                self.parent().settings_service.delete_student_payment(
                    int(p.get("student_id")),
                    int(p.get("school_year_id")),
                    str(p.get("mois") or ""),
                )
        except Exception as e:
            QMessageBox.critical(self, "Erreur", str(e))
            return
        QMessageBox.information(
            self, "Succès", "Paiements supprimés."
        )
        parent = self.parent()
        if hasattr(parent, "_charger_paiements"):
            parent._charger_paiements()
        self.accept()

    def _ouvrir_recu(self, item):
        try:
            _row = item.row()
        except AttributeError:
            _row = self.table.currentRow()
        _date_item = self.table.item(_row, 0)
        _date_sel = _date_item.data(256) if _date_item else None
        recs = [
            p for p in self.paiements
            if str(p.get("date_paiement") or "") == str(_date_sel or "")
        ]
        if not recs:
            return
        est_regularisation = any(
            str(p.get("mode_paiement") or "") == "R\u00e9gularisation"
            for p in recs
        )
        remise = max(
            [float(p.get("remise") or 0) for p in recs] or [0.0]
        )
        montant = sum(
            float(p.get("montant") or 0) for p in recs
        )
        montants_par_mois = {}
        if est_regularisation:
            regs = [
                p for p in recs
                if str(p.get("mode_paiement") or "") == "R\u00e9gularisation"
            ]
            for p in regs:
                m = str(p.get("mois") or "")
                montants_par_mois[m] = {
                    "montant": float(
                        p.get("regularisation")
                        or p.get("montant") or 0
                    ),
                    "avancement": False,
                    "regularisation": True,
                }
            montant_net = sum(
                v["montant"] for v in montants_par_mois.values()
            )
            mois = [
                "Mois r\u00e9gularis\u00e9 : " + m + " (" + (
                    f"{montants_par_mois[m]['montant']:,.0f} KMF"
                    .replace(",", " ")
                ) + ")"
                for m in montants_par_mois
            ]
            remise_recu = 0.0
        else:
            for p in recs:
                m = str(p.get("mois") or "")
                montants_par_mois[m] = {
                    "montant": float(p.get("montant") or 0),
                    "avancement": (
                        p.get("mode_paiement") == "Avancement"
                    ),
                }
            montant_net = max(montant - remise, 0)
            mois = list(montants_par_mois.keys())
            remise_recu = remise
        parent = self.parent()
        modes = [
            m for m, c in (
                ("En Esp\u00e8ce", parent.case_espece_form),
                ("Par ch\u00e8que", parent.case_cheque_form),
            ) if c.isChecked()
        ]
        recu = RecuDialog(
            student=parent.student,
            montant=(
                f"{montant_net:,.0f} KMF".replace(",", " ")
            ),
            mois=mois,
            dates={},
            montant_total=montant_net,
            classe_nom=parent.classe_combo.currentText(),
            parent=parent,
            modes_paiement=modes,
            utilisateur=_nom_utilisateur_connecte(parent),
            remise=remise_recu,
            montants_par_mois=montants_par_mois,
        )
        recu.exec()


class RecuDialog(QDialog):
    """Reçu de paiement d'Écolage."""

    def __init__(
        self,
        student: Dict[str, Any],
        montant: str,
        mois: list,
        classe_nom: str,
        parent: Optional[QWidget] = None,
        modes_paiement: Optional[list] = None,
        utilisateur: Optional[str] = None,
        dates: Optional[dict] = None,
        montant_total: Optional[float] = None,
        remise: Optional[float] = None,
        montants_par_mois: Optional[dict] = None,
        regularisation: bool = False,
        avancement: float = 0.0,
    ):
        super().__init__(parent)
        self.student = student
        self.montant = montant
        self.mois = mois
        self.dates = dates or {}
        self.montants_par_mois = montants_par_mois or {}
        self.montant_total_param = montant_total
        self.classe_nom = classe_nom
        self.modes_paiement = modes_paiement or []
        self.utilisateur = utilisateur or ""
        self.remise = remise or 0.0
        self.regularisation = bool(regularisation)
        self.avancement = float(avancement or 0.0)

        self.setWindowTitle("Reçu de paiement - ENOUMECO")
        self.resize(700, 800)
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet(
            """
            QDialog { background-color: white; }
            QLabel { color: #000000; }
            """
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 30, 30, 30)
        layout.setSpacing(12)

        # ----- Titre ECOLAGE -----
        # POLICE RECUS
        titre = QLabel("ECOLAGE")
        titre.setAlignment(Qt.AlignCenter)
        titre.setStyleSheet(
            "font-family: 'Berlin Sans FB Demi';"
            "font-size: 22px; font-weight: bold;"
            "color: #000000;"
        )
        layout.addWidget(titre)

        # ----- LOGO CENTRE V3 -----
        # Montant total = montant formulaire x mois cochs
        try:
            montant_unitaire = float(
                self.montant.replace("KMF", "")
                .replace(" ", "")
                .replace("\xa0", "")
            )
        except ValueError:
            montant_unitaire = 0.0

        nb_mois = len(self.mois) if self.mois else 0
        if self.montant_total_param is not None:
            self.montant_total = self.montant_total_param
        else:
            self.montant_total = montant_unitaire * nb_mois

        entete = QHBoxLayout()
        entete.setSpacing(10)

        # Cadre école (gauche, rduit)
        cadre_ecole = QFrame()
        cadre_ecole.setFrameShape(QFrame.Box)
        cadre_ecole.setLineWidth(2)
        cadre_ecole.setStyleSheet(
            "background-color: white;"
        )
        ecole_layout = QVBoxLayout(cadre_ecole)
        ecole_layout.setContentsMargins(4, 4, 4, 4)
        ecole_layout.setSpacing(1)

        for texte in (
            "école de la Nouvelle Méthode",
            "de l'Enseignement Coranique & Franco-Arabe",
            "Tél : 7732080 - 3332080",
            "Moroni Magoudjou",
        ):
            lbl = QLabel(texte)
            lbl.setAlignment(Qt.AlignCenter)
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                "font-size: 10pt; color: #000000;"
            )
            ecole_layout.addWidget(lbl)

        entete.addWidget(cadre_ecole, 1)

        # Logo centré entre les deux cadres
        logo = QLabel()
        logo.setAlignment(Qt.AlignCenter)
        logo_path = (
            Path(__file__).resolve().parent.parent
            / "assets" / "images" / "logo_enoumeco_transparent.png"
        )
        if logo_path.is_file():
            pixmap = QPixmap(str(logo_path))
            if not pixmap.isNull():
                logo.setPixmap(
                    pixmap.scaled(
                        70, 70,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )
        logo.setStyleSheet(
            "background-color: white;"
        )
        if logo.pixmap() is None or logo.pixmap().isNull():
            logo.setText("🏫")
            logo.setStyleSheet(
                "font-size: 32px; background-color: white;"
            )
        entete.addWidget(
            logo, 0, Qt.AlignHCenter | Qt.AlignVCenter
        )

        # Montant : libellé et cadre sur la mme ligne
        ligne_montant = QHBoxLayout()
        ligne_montant.setSpacing(6)

        ligne_montant.addStretch()  # pousse le bloc  droite

        lbl_titre_montant = QLabel("Montant :")
        lbl_titre_montant.setStyleSheet(
            "font-size: 12pt; font-weight: bold;"
            "color: #000000; background-color: white;"
        )
        ligne_montant.addWidget(lbl_titre_montant)

        cadre_montant = QFrame()
        cadre_montant.setFrameShape(QFrame.Box)
        cadre_montant.setLineWidth(2)
        cadre_montant.setFixedHeight(38)  # ~1 cm
        cadre_montant.setStyleSheet(
            "background-color: white;"
        )
        montant_layout = QHBoxLayout(cadre_montant)
        montant_layout.setContentsMargins(6, 1, 6, 1)

        # CHIFFRES 14PT
        lbl_valeur_montant = QLabel(
            f"<b><span style='color:#000000; font-size:16pt'>"
            + f"{self.montant_total:,.0f}".replace(",", " ")
            + "</span></b> "
            + "<span style='font-size:14pt'>KMF</span>"
        )
        lbl_valeur_montant.setAlignment(Qt.AlignCenter)
        lbl_valeur_montant.setTextFormat(Qt.RichText)
        lbl_valeur_montant.setStyleSheet(
            "background-color: white;"
        )
        montant_layout.addWidget(lbl_valeur_montant)

        ligne_montant.addWidget(cadre_montant)
        ligne_montant.addStretch()

        entete.addLayout(ligne_montant, 1)
        layout.addLayout(entete)

        # Titre REÇU
        recu_titre = QLabel("REÇU")
        recu_titre.setAlignment(Qt.AlignCenter)
        recu_titre.setStyleSheet(
            "font-family: 'Berlin Sans FB Demi';"
            "font-size: 20px; font-weight: bold;"
            "text-decoration: underline;"
        )
        layout.addWidget(recu_titre)

        # ----- Nom et prnom -----
        nom_prenom = (
            str(self.student.get("nom") or "").upper()
            + " "
            + str(self.student.get("prenom") or "").title()
        )
        champ_nom = QLabel(
            "élève : " + (nom_prenom.strip() or "—")
        )
        champ_nom.setStyleSheet(
            "border: 1px solid #000000; border-radius: 4px;"
            "padding: 6px;"
        )
        layout.addWidget(champ_nom)

        # ----- Matricule / Classe -----
        ligne_mc = QHBoxLayout()
        matricule = QLabel(
            "Matricule : "
            + str(self.student.get("matricule") or "—")
        )
        matricule.setStyleSheet(
            "border: 1px solid #000000; border-radius: 4px;"
            "padding: 6px;"
        )
        classe = QLabel(
            "Classe : " + (self.classe_nom or "—")
        )
        classe.setStyleSheet(
            "border: 1px solid #000000; border-radius: 4px;"
            "padding: 6px;"
        )
        ligne_mc.addWidget(matricule, 1)
        ligne_mc.addWidget(classe, 1)
        layout.addLayout(ligne_mc)

        # ----- Mois payés avec montants et remise -----
        if self.mois:
            lignes = []
            for mois in self.mois:
                info = self.montants_par_mois.get(mois, {})
                montant_mois = info.get("montant")
                if montant_mois is None:
                    texte_montant = self.montant
                else:
                    texte_montant = (
                        f"{montant_mois:,.0f} KMF".replace(
                            ",", " "
                        )
                    )
                prefixe = (
                    "Mois avancé "
                    if info.get("avancement")
                    else ""
                )
                date_paiement = self.dates.get(mois)
                ligne = (
                    f"{prefixe}{mois} : {texte_montant}"
                )
                if date_paiement:
                    ligne += f"  payé le {date_paiement}"
                lignes.append(ligne)

            if self.regularisation and self.avancement > 0:
                lignes.append(
                    "Régularisation (avancement déduit) : -"
                    + f"{self.avancement:,.0f}".replace(",", " ")
                    + " KMF"
                )

            remise_recu = (
                getattr(self, "remise", 0.0) or 0.0
            )
            _parent = self.parent()
            if (
                remise_recu == 0
                and _parent is not None
                and hasattr(_parent, "input_remise")
            ):
                try:
                    remise_recu = float(
                        _parent.input_remise.text().strip()
                        or 0
                    )
                except (TypeError, ValueError):
                    remise_recu = 0.0

            if remise_recu > 0:
                lignes.append(
                    '<span style="color:#000000;'
                    ' font-weight:bold;">'
                    + "Remise : -"
                    + f"{remise_recu:,.0f}".replace(
                        ",", " "
                    )
                    + " KMF</span>"
                )

            champ_mois = QLabel(
                "Mois payés :<br>"
                + "<br>".join(lignes)
            )
        else:
            champ_mois = QLabel("Mois payés : Aucun mois")
        champ_mois.setTextFormat(Qt.RichText)
        champ_mois.setWordWrap(True)
        champ_mois.setStyleSheet(
            "border: 1px solid #000000; border-radius: 4px;"
            "padding: 6px;"
        )
        layout.addWidget(champ_mois)

        # ----- Montant en lettres -----
        # LETTRES V3 : libelle normal, traduction en italique
        champ_lettres = QLabel(
            "Montant en lettres : "
            + "<i><b>"
            + montant_en_lettres(self.montant_total)
            + "</b></i>"
        )
        champ_lettres.setWordWrap(True)
        # ALIGNEMENTS RECU
        champ_lettres.setAlignment(Qt.AlignLeft)
        champ_lettres.setStyleSheet(
            "border: 1px solid #000000; border-radius: 4px;"
            "padding: 6px; font-size: 12pt;"
            "background-color: white;"
        )
        layout.addWidget(champ_lettres)

        # ----- Date + Espèce/Chèque -----
        ligne_date = QHBoxLayout()
        from datetime import date as _date
        date_du_jour = QLabel(
            "Moroni, le "
            + _date.today().strftime("%d/%m/%Y")
        )
        date_du_jour.setStyleSheet(
            "border: 1px solid #000000; border-radius: 4px;"
            "padding: 6px;"
        )
        ligne_date.addWidget(date_du_jour, 2)

        # MODES IMPORTES DU FORMULAIRE
        modes_texte = (
            ", ".join(self.modes_paiement)
            if self.modes_paiement
            else "Non précisé"
        )
        lbl_modes = QLabel(
            f"Mode de paiement : {modes_texte}"
        )
        lbl_modes.setStyleSheet(
            "background-color: white; font-weight: bold;"
        )
        ligne_date.addWidget(lbl_modes)
        layout.addLayout(ligne_date)

        # ----- Signature + N° d'ordre -----
        ligne_bas = QHBoxLayout()
        # UTILISATEUR RECU
        signature = QLabel("Signature : __________________")
        col_signature = QVBoxLayout()
        col_signature.setSpacing(2)
        col_signature.addWidget(signature)
        lbl_utilisateur = QLabel(
            f"Caissier (e) : {self.utilisateur}"
        )
        lbl_utilisateur.setStyleSheet(
            "background-color: white;"
        )
        col_signature.addWidget(lbl_utilisateur)
        ligne_bas.addLayout(col_signature, 1)

        from datetime import datetime as _datetime
        numero_ordre = QLabel(
            "N° d'ordre : "
            + _datetime.now().strftime("%Y%m%d")
            + "-"
            + str(self.student.get("id") or "0")
        )
        numero_ordre.setStyleSheet(
            "color: #000000; font-weight: bold;"
            "background-color: white;"
        )
        ligne_bas.addWidget(numero_ordre)
        layout.addLayout(ligne_bas)

        # ----- Bouton Imprimer -----
        btn_imprimer = QPushButton("🖨️ Imprimer")
        btn_imprimer.clicked.connect(self.imprimer)
        layout.addWidget(btn_imprimer)

    def imprimer(self):
        """Imprime le reçu sur imprimante thermique 80 mm."""
        try:
            from PySide6.QtPrintSupport import (
                QPrinter, QPrintDialog,
            )
            from PySide6.QtGui import (
                QTextDocument, QPageSize, QPageLayout,
            )
            from PySide6.QtCore import QSizeF
        except ImportError:
            QMessageBox.warning(
                self, "Impression",
                "Le module d'impression n'est pas disponible."
            )
            return

        lignes_mois = []
        for mois in self.mois:
            info = self.montants_par_mois.get(mois, {})
            montant_mois = info.get("montant")
            if montant_mois is None:
                texte_montant = self.montant
            else:
                texte_montant = (
                    f"{montant_mois:,.0f} KMF".replace(",", " ")
                )
            prefixe = (
                "Mois avancé " if info.get("avancement") else ""
            )
            lignes_mois.append(
                f"{prefixe}{mois} : {texte_montant}"
            )
        if self.regularisation and self.avancement > 0:
            lignes_mois.append(
                "Régularisation (avancement déduit) : -"
                + f"{self.avancement:,.0f}".replace(",", " ")
                + " KMF"
            )
        if self.remise and self.remise > 0:
            lignes_mois.append(
                "Remise : -"
                + f"{self.remise:,.0f}".replace(",", " ")
                + " KMF"
            )

        modes_texte = (
            ", ".join(self.modes_paiement)
            if self.modes_paiement
            else "Non précisé"
        )
        nom_prenom = (
            str(self.student.get("nom") or "").upper()
            + " "
            + str(self.student.get("prenom") or "").title()
        )

        logo_path = (
            Path(__file__).resolve().parent.parent
            / "assets" / "images"
            / "logo_enoumeco_transparent.png"
        )
        logo_uri = logo_path.as_uri() if logo_path.is_file() else ""
        from datetime import date as _date
        date_du_jour = _date.today().strftime("%d/%m/%Y")
        total_texte = f"{self.montant_total:,.0f}".replace(",", " ")
        from datetime import datetime as _datetime
        numero_ordre = (
            _datetime.now().strftime("%Y%m%d")
            + "-" + str(self.student.get("id") or "0")
        )
        
        html = f"""
<div style='text-align:center; font-family:Arial; margin:0; padding:0;'>
    <img src='{logo_uri}' width='250' style='margin:0; padding:0; display:block;'><br>
    <div style='font-size:18pt; line-height:1.3;'>
        École de la Nouvelle Méthode de l'Enseignement<br>
        Coranique &amp; Franco-Arabe<br>
        Tél : 7732080 - 3332080 — Moroni Magoudjou
    </div>
    <div style='font-size:20pt; font-weight:bold; margin:10px 0;'>
        REÇU D'ÉCOLAGE
    </div>
</div>
<hr style='margin:2px 0;'>
<table width='100%' style='width:100%;' cellpadding='1' cellspacing='0'
    style='font-size:16pt; font-family:Arial;'>
    <tr><td><b>Élève :</b> {nom_prenom.strip() or '—'}</td></tr>
    <tr><td>
        <b>Matricule :</b> {self.student.get('matricule') or '—'}
        &nbsp;&nbsp;
        <b>Classe :</b> {self.classe_nom or '—'}
    </td></tr>
    <tr><td>
        <b>Mode :</b> {modes_texte}
        &nbsp;&nbsp;
        <b>Date :</b> {date_du_jour}
    </td></tr>
</table>
<hr style='margin:2px 0;'>
<div style='font-size:16pt; font-family:Arial;'>
    <b>Mois payés :</b><br>
    {'<br>'.join(lignes_mois) or 'Aucun mois'}
</div>
<hr style='margin:2px 0;'>
{('<div style=\'text-align:center; font-size:16pt; font-weight:bold; font-family:Arial; border:2px solid #000000; padding:4px; margin:4px 0;\'>Remise : -' + format(self.remise, ',.0f').replace(',', ' ') + ' KMF</div>') if (self.remise and self.remise > 0) else ''}
<div style='text-align:center; font-size:16pt;
    font-weight:bold; font-family:Arial;'>
    MONTANT TOTAL PAYÉ : {total_texte} KMF
</div>
<div style='text-align:center; font-size:16pt; font-family:Arial; margin-top:3px;'>
    Montant payé en lettres : <b>{nombre_en_lettres(int(total_texte.replace(' ', '').replace('\u202f', '')))} francs comoriens</b>
</div>
<hr style='margin:2px 0;'>
<table width='100%' style='width:100%;' cellpadding='1' cellspacing='0'
    style='font-size:16pt; font-family:Arial;'>
    <tr>
        <td><b>Caissier(e) :</b> {self.utilisateur or '—'}</td>
        <td align='center' style='white-space:nowrap;'>
            <b>N° d'ordre :</b> {numero_ordre}
        </td>
    </tr>
    <tr><td colspan='2' style='height:5cm;'></td></tr>
    <tr><td colspan='2'>Signature : ____________________</td></tr>
</table>
"""

        imprimante = QPrinter(QPrinter.PrinterMode.HighResolution)
        imprimante.setFullPage(True)
        imprimante.setPageSize(
            QPageSize(
                QSizeF(79.5, 297),
                QPageSize.Unit.Millimeter,
            )
        )
        from PySide6.QtCore import QMarginsF
        imprimante.setPageMargins(
            QMarginsF(5, 0, 5, 3),
            QPageLayout.Unit.Millimeter,
        )
        dialogue = QPrintDialog(imprimante, self)
        if dialogue.exec() == QPrintDialog.DialogCode.Accepted:
            document = QTextDocument()
            document.setHtml(html.replace(",", " "))
            document.setDocumentMargin(0)
            document.setPageSize(
                imprimante.pageRect(
                    QPrinter.Unit.DevicePixel
                ).size()
            )
            document.print_(imprimante)


class PaymentForm(QDialog):
    """Formulaire de paiement mensuel d'un élève."""

    MOIS = [
        "Septembre", "Octobre", "Novembre", "Décembre",
        "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
    ]

    def __init__(self, student, api_client, parent=None):
        super().__init__(parent)
        self.student = student
        self.api_client = api_client
        self.ecolage_rules = []
        self.mois_cases = {}
        self.mois_initiaux = set()
        self.setWindowTitle("Paiement de l'élève")
        self.setWindowFlags(
            self.windowFlags()
            | Qt.WindowMinMaxButtonsHint
            | Qt.WindowMaximizeButtonHint
        )
        self.resize(950, 640)
        self._build_ui()
        self._charger_donnees()

    def _build_ui(self):
        from services.settings_service import SettingsService
        from PySide6.QtWidgets import QDateEdit
        from PySide6.QtCore import QDate

        self.settings_service = SettingsService(self.api_client)

        conteneur = QWidget()
        layout = QVBoxLayout(conteneur)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(conteneur)
        layout_exterieur = QVBoxLayout(self)
        layout_exterieur.setContentsMargins(0, 0, 0, 0)
        layout_exterieur.addWidget(scroll)

        identite = QGroupBox("Identité de l'élève")
        form = QFormLayout(identite)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Normal", "Boursier"])

        self.lbl_matricule = QLabel("—")
        self.photo_label = QLabel("📷")
        self.photo_label.setFixedSize(90, 110)
        self.photo_label.setAlignment(Qt.AlignCenter)

        self.lbl_nom = QLabel("—")
        self.lbl_prenom = QLabel("—")
        self.lbl_date = QLabel("—")
        self.lbl_lieu = QLabel("—")
        self.lbl_ecolage = QLabel("—")

        for widget in (
            self.lbl_matricule, self.lbl_nom, self.lbl_prenom,
            self.lbl_date, self.lbl_lieu, self.lbl_ecolage,
        ):
            widget.setStyleSheet(
                "background:#f8fafc;border:1px solid #e2e8f0;"
                "border-radius:6px;padding:6px;"
            )

        # MODE PAIEMENT V2
        self.case_espece_form = QCheckBox("En Espèce")
        self.case_cheque_form = QCheckBox("Par chèque")
        self.modes_paiement_form = []

        ligne_mode = QHBoxLayout()
        ligne_mode.setSpacing(10)
        self.mode_combo.setFixedWidth(120)  # champ raccourci
        ligne_mode.addWidget(self.mode_combo)
        ligne_mode.addWidget(self.case_espece_form)
        ligne_mode.addWidget(self.case_cheque_form)
        self.input_remise = QLineEdit()
        self.input_remise.setPlaceholderText("0")
        self.input_remise.setFixedWidth(100)
        self.label_montant_total = QLabel("0 KMF")
        self.label_montant_total.setStyleSheet(
            "font-weight:bold;color:#166534;"
        )
        ligne_mode.addWidget(QLabel("Remise :"))
        ligne_mode.addWidget(self.input_remise)
        ligne_mode.addWidget(QLabel("Montant Total Payé :"))
        ligne_mode.addWidget(self.label_montant_total)
        ligne_mode.addStretch()
        form.addRow("Mode de paiement :", ligne_mode)
        form.addRow("Matricule :", self.lbl_matricule)
        form.addRow("Photo :", self.photo_label)
        form.addRow("Nom :", self.lbl_nom)
        form.addRow("Prnom :", self.lbl_prenom)
        form.addRow("Date de naissance :", self.lbl_date)
        form.addRow("Lieu de naissance :", self.lbl_lieu)
        self.lbl_avancement = QLabel("—")
        hbox_eco = QHBoxLayout()
        self.lbl_ecolage.setMaximumWidth(120)
        hbox_eco.addWidget(self.lbl_ecolage)
        self.lbl_avancement_titre = QLabel(
            "Avancement Ecolage :"
        )
        hbox_eco.addWidget(self.lbl_avancement_titre)
        hbox_eco.addWidget(self.lbl_avancement)
        hbox_eco.addStretch()
        form.addRow("Écolage mensuel :", hbox_eco)
        self.chk_regularisation = QCheckBox("Régularisation")
        self.chk_regularisation.setEnabled(False)
        self.chk_regularisation.toggled.connect(self._on_regularisation)
        form.addRow("", self.chk_regularisation)
        layout.addWidget(identite)

        scolarite = QGroupBox("Scolarité")
        sform = QFormLayout(scolarite)

        self.filtre_maternelle = QCheckBox("Maternelle")
        self.filtre_primaire = QCheckBox("Primaire")
        filtres = QHBoxLayout()
        filtres.addWidget(self.filtre_maternelle)
        filtres.addWidget(self.filtre_primaire)
        filtres.addStretch()

        self.annee_combo = QComboBox()
        self.classe_combo = QComboBox()

        sform.addRow("Année scolaire :", self.annee_combo)
        sform.addRow("Filtre classes :", filtres)
        sform.addRow("Classe :", self.classe_combo)
        layout.addWidget(scolarite)

        mois_group = QGroupBox("Mois Scolaires")
        mois_grid = QGridLayout(mois_group)
        mois_grid.setHorizontalSpacing(15)
        mois_grid.setVerticalSpacing(8)
        self.mois_dates = {}
        for index, mois in enumerate(self.MOIS):
            cb = QCheckBox(mois)
            cb.setStyleSheet(
                "QCheckBox{color:#dc2626;font-weight:bold;}"
            )
            cb.toggled.connect(
                lambda coche, c=cb: self._couleur_mois(c)
            )
            self.mois_cases[mois] = cb
            cb.toggled.connect(self._maj_montant_total)

            date_edit = QDateEdit(QDate.currentDate())
            date_edit.setCalendarPopup(True)
            date_edit.setDisplayFormat("dd/MM/yyyy")
            date_edit.setEnabled(False)
            cb.toggled.connect(
                lambda coche, d=date_edit: (
                    self._on_mois_coche(coche, d)
                )
            )
            self.mois_dates[mois] = date_edit

            cellule = QVBoxLayout()
            cellule.setSpacing(2)
            cellule.addWidget(cb)
            cellule.addWidget(date_edit)
            mois_grid.addLayout(
                cellule, index // 5, index % 5
            )
        layout.addWidget(mois_group)

        boutons = QHBoxLayout()
        self.btn_save = QPushButton("💾 Enregistrer le paiement")
        self.btn_fermer = QPushButton("Fermer")
        self.btn_save.clicked.connect(self.on_save)
        self.btn_fermer.clicked.connect(self.reject)
        boutons.addWidget(self.btn_save)
        self.btn_loupe = QPushButton("🔍 Historique")
        self.btn_loupe.clicked.connect(self.afficher_historique)
        boutons.addWidget(self.btn_loupe)
        self.btn_recu = QPushButton("Afficher un Reçu")
        self.btn_recu.clicked.connect(self.afficher_recu)
        self.btn_recu.setEnabled(False)
        boutons.addWidget(self.btn_recu)
        boutons.addWidget(self.btn_fermer)
        boutons.addStretch()
        layout.addLayout(boutons)

        self.mode_combo.currentIndexChanged.connect(
            self._maj_ecolage
        )
        self.classe_combo.currentIndexChanged.connect(
            self._maj_ecolage
        )
        self.filtre_maternelle.toggled.connect(self._filtrer_classes)
        self.filtre_primaire.toggled.connect(self._filtrer_classes)
        self.input_remise.textChanged.connect(self._maj_montant_total)

    def _on_mois_coche(self, coche, date_edit):
        """Active la date et remet aujourd'hui si non renseignee."""
        from PySide6.QtCore import QDate as _QDate
        date_edit.setEnabled(coche)
        if (
            coche
            and date_edit.date() == _QDate(2000, 1, 1)
        ):
            date_edit.setDate(_QDate.currentDate())

    def _lire_avancement(self):
        try:
            return float(
                self.lbl_avancement.text()
                .replace("KMF", "").replace(" ", "").replace(",", "")
            )
        except ValueError:
            return 0.0

    def _maj_regularisation(self):
        avance = self._lire_avancement()
        if getattr(self, "chk_regularisation", None) is not None:
            self.chk_regularisation.setEnabled(avance != 0)
            if avance == 0 and self.chk_regularisation.isChecked():
                self.chk_regularisation.setChecked(False)

    def _on_regularisation(self, coche):
        from PySide6.QtCore import QDate
        avances = getattr(self, "mois_avances", set())
        self.mois_regularises = set()
        if not hasattr(self, "dates_avant_regularisation"):
            self.dates_avant_regularisation = {}
        for mois, cb in self.mois_cases.items():
            m_norm = self._normaliser_mois(mois)
            if m_norm not in avances:
                continue
            date_edit = self.mois_dates.get(mois)
            if coche:
                cb.setChecked(True)
                self.mois_regularises.add(m_norm)
                if date_edit is not None:
                    self.dates_avant_regularisation[m_norm] = date_edit.date()
                    date_edit.setDate(QDate.currentDate())
                cb.setStyleSheet(
                    "QCheckBox{color:#16a34a;font-weight:bold;}"
                )
            else:
                if date_edit is not None and m_norm in self.dates_avant_regularisation:
                    date_edit.setDate(self.dates_avant_regularisation[m_norm])
                self._couleur_mois(cb)
        self._maj_montant_total()
    def _maj_montant_total(self):
        """Calcule : (écolage mensuel × mois cochés) - remise."""
        try:
            ecolage = float(
                self.lbl_ecolage.text()
                .replace("KMF", "").replace(" ", "")
                .replace(",", "")
            )
        except ValueError:
            ecolage = 0.0
        try:
            remise = float(
                self.input_remise.text().strip()
                .replace(" ", "").replace(",", "")
            )
        except ValueError:
            remise = 0.0
        self._maj_regularisation()
        if (
            getattr(self, "chk_regularisation", None) is not None
            and self.chk_regularisation.isChecked()
        ):
            total = max(
                ecolage - self._lire_avancement() - remise, 0
            )
            self.label_montant_total.setText(
                f"{total:,.0f} KMF".replace(",", " ")
            )
            self.btn_recu.setEnabled(True)
            return

        nb_mois = sum(
            1 for cb in self.mois_cases.values() if cb.isChecked()
        )
        total = max(ecolage * nb_mois - remise, 0)
        self.label_montant_total.setText(
            f"{total:,.0f} KMF".replace(",", " ")
        )
        self.btn_recu.setEnabled(nb_mois > 0)

    def _couleur_mois(self, cb):
        """Bleu si avancement non coch?, vert si coch?."""
        mois = None
        for m, checkbox in self.mois_cases.items():
            if checkbox is cb:
                mois = m
                break
        if mois is None:
            return
        m_norm = self._normaliser_mois(mois)
        if m_norm in getattr(self, "mois_avances", set()):
            if cb.isChecked():
                cb.setStyleSheet(
                    "QCheckBox { color: green; font-weight: bold; }"
                )
                # Masquer le champ Avancement Ecolage (mois paye)
                self.lbl_avancement.hide()
                self.lbl_avancement_titre.hide()
            else:
                cb.setStyleSheet(
                    "QCheckBox { color: blue; font-weight: bold; }"
                )
                # Afficher le champ Avancement Ecolage (non paye)
                self.lbl_avancement.show()
                self.lbl_avancement_titre.show()
        else:
            if cb.isChecked():
                cb.setStyleSheet(
                    "QCheckBox{color:#16a34a;font-weight:bold;}"
                )
            else:
                cb.setStyleSheet(
                    "QCheckBox{color:#dc2626;font-weight:bold;}"
                )


    def _filtrer_classes(self):
        maternelle = self.filtre_maternelle.isChecked()
        primaire = self.filtre_primaire.isChecked()
        for i in range(1, self.classe_combo.count()):
            data = self.classe_combo.itemData(i)
            categorie = str(
                (data or {}).get(
                    "category_nom",
                    (data or {}).get("categorie", ""),
                ) or ""
            ).strip().lower()
            category_id = (data or {}).get("category_id")
            est_mat = (
                "maternelle" in categorie or category_id == 1
            )
            est_pri = (
                "primaire" in categorie or category_id == 2
            )
            visible = True
            if maternelle and not primaire:
                visible = est_mat
            elif primaire and not maternelle:
                visible = est_pri
            self.classe_combo.model().item(i).setEnabled(visible)

    def _charger_donnees(self):
        student = self.student
        mode = str(
            student.get("mode_paiement") or "Normal"
        )
        index = self.mode_combo.findText(mode)
        self.mode_combo.setCurrentIndex(
            index if index >= 0 else 0
        )

        self.lbl_matricule.setText(
            str(student.get("matricule") or "Sans matricule")
        )
        self.lbl_nom.setText(
            str(student.get("nom") or "—")
        )
        self.lbl_prenom.setText(
            str(student.get("prenom") or "—")
        )
        self.lbl_date.setText(
            str(student.get("date_naissance") or "—")
        )
        self.lbl_lieu.setText(
            str(student.get("lieu_naissance") or "—")
        )

        photo = student.get("photo")
        if photo:
            self._charger_photo(photo)

        try:
            annees = self.settings_service.get_school_years_settings()
            if isinstance(annees, dict):
                annees = (
                    annees.get("items")
                    or annees.get("data")
                    or annees.get("results")
                    or []
                )
            for annee in annees:
                self.annee_combo.addItem(
                    str(
                        annee.get("libelle")
                        or annee.get("nom")
                        or annee.get("annee")
                        or "—"
                    ),
                    annee.get("id"),
                )
            self._select_combo(
                self.annee_combo,
                student.get("school_year_id"),
            )
        except Exception as error:
            pass

        try:
            classes = self.settings_service.get_classes_settings()
            self.classe_combo.addItem("— Choisir —", None)
            for classe in classes:
                self.classe_combo.addItem(
                    str(classe.get("nom", "")), classe
                )
            self._select_combo(
                self.classe_combo,
                student.get("classe_id"),
            )
        except Exception:
            pass

        try:
            rules = self.settings_service.get_ecolage_rules()
            if isinstance(rules, dict):
                rules = rules.get("items", rules.get("data", []))
            self.ecolage_rules = (
                rules if isinstance(rules, list) else []
            )
        except Exception:
            self.ecolage_rules = []

        self._maj_ecolage()
        self._charger_paiements()

    def _select_combo(self, combo, valeur):
        for i in range(combo.count()):
            data = combo.itemData(i)
            if data is None:
                continue
            if isinstance(data, dict):
                if data.get("id") == valeur:
                    combo.setCurrentIndex(i)
                    return
            elif data == valeur:
                combo.setCurrentIndex(i)
                return

    def _charger_photo(self, photo):
        try:
            url = str(photo)
            if url.startswith("/"):
                url = (
                    self.api_client.base_url.rstrip("/")
                    + url
                )
            response = self.api_client.client.get(url)
            if response.status_code == 200:
                pixmap = QPixmap()
                if pixmap.loadFromData(response.content):
                    self.photo_label.setPixmap(
                        pixmap.scaled(
                            90, 110,
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation,
                        )
                    )
        except Exception:
            pass

    def _maj_ecolage(self):
        classe_data = self.classe_combo.currentData()
        classe_id = (
            classe_data.get("id")
            if isinstance(classe_data, dict) else None
        )
        mode = self.mode_combo.currentText()
        montant_final = float(
            self.student.get("ecolage_final") or 0
        )
        if montant_final <= 0:
            base = 0.0
            for rule in self.ecolage_rules:
                if (
                    rule.get("classe_id") == classe_id
                    and rule.get("mode_paiement") == mode
                ):
                    base = float(rule.get("montant") or 0)
                    break
            if base <= 0:
                for rule in self.ecolage_rules:
                    if (
                        rule.get("classe_id") == classe_id
                        and rule.get("mode_paiement") == "Normal"
                    ):
                        base = float(rule.get("montant") or 0)
                        break
            if str(
                self.student.get("remise_50", "")
            ).lower() in ("true", "1", "yes"):
                base = base / 2
            garderie = 0.0
            if str(
                self.student.get("garderie_inclus", "")
            ).lower() in ("true", "1", "yes"):
                garderie = float(
                    self.student.get("garderie") or 0
                )
            coranique = 0.0
            if str(
                self.student.get("coranique_inclus", "")
            ).lower() in ("true", "1", "yes"):
                coranique = 3500.0
            montant_final = max(
                base + garderie + coranique, 0
            )
        if montant_final > 0:
            self.lbl_ecolage.setText(
                f"{montant_final:,.0f} KMF".replace(",", " ")
            )
        else:
            self.lbl_ecolage.setText("-")
    def _normaliser_mois(self, texte):
        """Normalise un nom de mois (sans accent, minuscule)."""
        import unicodedata
        texte = str(texte or "").strip().lower()
        texte = unicodedata.normalize("NFKD", texte)
        texte = "".join(
            c for c in texte if not unicodedata.combining(c)
        )
        return texte

    def _charger_paiements(self):
        """Charge les mois payes et les avancements."""
        try:
            paiements = (
                self.settings_service.get_student_payments(
                    student_id=self.student.get("id"),
                )
            )
        except Exception as e:
            paiements = []
        resume = ", ".join(
            f"{p.get('mois')}={p.get('mode_paiement')}"
            for p in (paiements if isinstance(paiements, list) else [])
            if isinstance(p, dict)
        )
        payes = set()
        self.mois_avances = set()
        self.mois_regularises = set()
        self.dates_avant_regularisation = {}
        total_avancement = 0.0
        if isinstance(paiements, dict):
            paiements = (
                paiements.get("results")
                or paiements.get("items")
                or []
            )
        for p in (paiements if isinstance(paiements, list) else []):
            if not isinstance(p, dict):
                continue
            mode = str(p.get("mode_paiement") or "")
            mois = p.get("mois")
            if not mois:
                continue
            mois_norm = self._normaliser_mois(mois)
            if mode == "Avancement":
                self.mois_avances.add(mois_norm)
                try:
                    total_avancement += float(
                        p.get("montant") or 0
                    )
                except (ValueError, TypeError):
                    pass
            else:
                payes.add(mois_norm)
        self.mois_initiaux = set(payes)
        # Restaurer la remise stockee uniquement si le paiement date d'aujourd'hui
        remise_stockee = 0.0
        date_dernier_paiement = ""
        for p in (paiements if isinstance(paiements, list) else []):
            if isinstance(p, dict):
                try:
                    r = float(p.get("remise") or 0)
                except (TypeError, ValueError):
                    r = 0.0
                if r > 0:
                    remise_stockee = r
                d = str(p.get("date_paiement") or "")[:10]
                if d > date_dernier_paiement:
                    date_dernier_paiement = d
        from datetime import date as _date_remise
        aujourd_hui_remise = _date_remise.today().isoformat()
        self.paiement_du_jour = (
            date_dernier_paiement == aujourd_hui_remise
        )
        if remise_stockee > 0 and self.paiement_du_jour:
            self.input_remise.setText(f"{remise_stockee:g}")
        else:
            self.input_remise.setText("")
        # Afficher le montant avancement
        self.lbl_avancement.setText(
            f"{total_avancement:,.0f} KMF".replace(",", " ")
        )
        # Dates de paiement enregistrees par mois (payes + avancements)
        self.dates_paiement_mois = {}
        for p in (paiements if isinstance(paiements, list) else []):
            if not isinstance(p, dict):
                continue
            mois_p = p.get("mois")
            if not mois_p:
                continue
            m_norm_p = self._normaliser_mois(mois_p)
            date_p = str(p.get("date_paiement") or "")[:10]
            if date_p:
                self.dates_paiement_mois[m_norm_p] = date_p

        from PySide6.QtCore import QDate as _QDate
        for mois, cb in self.mois_cases.items():
            m_norm = self._normaliser_mois(mois)
            est_paye = m_norm in payes
            est_avance = m_norm in self.mois_avances
            cb.setChecked(est_paye)
            self._couleur_mois(cb)
            date_edit = self.mois_dates.get(mois)
            if date_edit is None:
                continue
            date_str = self.dates_paiement_mois.get(m_norm)
            if (est_paye or est_avance) and date_str:
                try:
                    annee, mois_num, jour = date_str.split("-")
                    date_edit.setDate(
                        _QDate(
                            int(annee), int(mois_num), int(jour)
                        )
                    )
                except (ValueError, IndexError):
                    pass
            else:
                date_edit.setMinimumDate(_QDate(2000, 1, 1))
                date_edit.setSpecialValueText("—")
                date_edit.setDate(_QDate(2000, 1, 1))


        # Calculer le montant du jour (mois + avancement)
        from datetime import date as _date
        aujourd_hui = _date.today().isoformat()
        montant_du_jour = 0.0
        mois_normaux_du_jour = []
        mois_avances_du_jour = []
        for p in (paiements if isinstance(paiements, list) else []):
            if not isinstance(p, dict):
                continue
            if str(p.get("date_paiement") or "")[:10] == aujourd_hui:
                try:
                    montant_du_jour += float(
                        p.get("montant") or 0
                    )
                except (ValueError, TypeError):
                    pass
                mode_p = str(p.get("mode_paiement") or "")
                mois_p = str(p.get("mois") or "")
                if mode_p == "Avancement":
                    mois_avances_du_jour.append(mois_p)
                else:
                    mois_normaux_du_jour.append(mois_p)
        self.montant_recu_du_jour = montant_du_jour
        self.mois_normaux_du_jour = mois_normaux_du_jour
        self.mois_avances_du_jour = mois_avances_du_jour
        self._maj_montant_total()
        if not getattr(self, "paiement_du_jour", True):
            self.label_montant_total.setText("")

    def _libelle_mois_du_jour(self):
        """Construit le libelle des mois payes du jour."""
        normaux = getattr(self, "mois_normaux_du_jour", [])
        avances = getattr(self, "mois_avances_du_jour", [])
        if avances and not normaux:
            return [f"Avance du mois de {', '.join(avances)}"]
        if normaux and avances:
            return [
                f"{', '.join(normaux)} + Avance "
                f"{', '.join(avances)}"
            ]
        return list(normaux)

    def afficher_historique(self):
        """Ouvre la liste des dates de paiement enregistrées."""
        try:
            paiements = self.settings_service.get_student_payments(
                student_id=self.student.get("id"),
            )
        except Exception:
            paiements = []
        if isinstance(paiements, dict):
            paiements = (
                paiements.get("results")
                or paiements.get("items")
                or []
            )
        dialog = HistoriquePaiementsDialog(self, paiements)
        dialog.exec()

    def afficher_etat_paiements(self):
        """Ouvre l'etat global des paiements."""
        from PySide6.QtWidgets import QMessageBox
        try:
            paiements = self.settings_service.get_student_payments()
        except Exception as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return
        if isinstance(paiements, dict):
            paiements = paiements.get("results") or paiements.get("items") or []
        eleves = []
        try:
            donnees = self.settings_service.api_client.request(
                "GET", "/api/students",
                params={"page": 1, "limit": 10000},
            )
            if isinstance(donnees, dict):
                donnees = (donnees.get("results") or donnees.get("items")
                           or donnees.get("students") or [])
            if isinstance(donnees, list):
                eleves = donnees
        except Exception:
            eleves = []
        dialog = EtatPaiementsDialog(self, paiements, eleves, self.settings_service)
        dialog.exec()

    def afficher_recu(self):
        est_regularisation = bool(
            getattr(self, "chk_regularisation", None) is not None
            and self.chk_regularisation.isChecked()
        )
        """Ouvre la fenêtre du reçu de paiement."""
        mois_coches = [
            mois for mois, cb in self.mois_cases.items()
            if cb.isChecked()
        ]
        dates_coches = {
            mois: self.mois_dates[mois]
            .date().toString("dd/MM/yyyy")
            for mois in mois_coches
        }
        classe_data = self.classe_combo.currentData()
        classe_nom = (
            classe_data.get("nom")
            if isinstance(classe_data, dict)
            else ""
        )
        def _lire_montant(texte):
            try:
                return float(
                    str(texte).replace("KMF", "")
                    .replace(" ", "").replace("\xa0", "")
                    .replace(",", "")
                )
            except ValueError:
                return 0.0

        ecolage_mensuel = _lire_montant(self.lbl_ecolage.text())
        montant_total_paye = _lire_montant(
            self.label_montant_total.text()
        )
        avancement = _lire_montant(self.lbl_avancement.text())
        remise_recu = _lire_montant(
            self.input_remise.text()
        )

        # Construire les memes donnees que l'historique :
        # paiements du jour, montant reel par mois, avancement.
        try:
            paiements_recu = (
                self.settings_service.get_student_payments(
                    student_id=self.student.get("id"),
                )
            )
        except Exception:
            paiements_recu = []
        if isinstance(paiements_recu, dict):
            paiements_recu = (
                paiements_recu.get("results")
                or paiements_recu.get("items")
                or []
            )
        from datetime import date as _date
        aujourd_hui = _date.today().isoformat()
        montants_par_mois = {}
        for p in (
            paiements_recu
            if isinstance(paiements_recu, list) else []
        ):
            if not isinstance(p, dict):
                continue
            if (
                est_regularisation
                and str(p.get("mode_paiement") or "") == "Avancement"
            ):
                continue
            if (
                str(p.get("date_paiement") or "")[:10]
                != aujourd_hui
            ):
                continue
            m = str(p.get("mois") or "")
            montants_par_mois[m] = {
                "montant": float(p.get("montant") or 0),
                "avancement": (
                    p.get("mode_paiement") == "Avancement"
                ),
            }
        if est_regularisation:
            _mois_reg = [
                m for m in mois_coches
                if self._normaliser_mois(m)
                in getattr(self, "mois_avances", set())
            ]
            if _mois_reg:
                _nb_reg = len(_mois_reg)
                _total_reg = max(
                    ecolage_mensuel * _nb_reg - avancement, 0.0
                )
                _part_reg = _total_reg / _nb_reg
                montants_par_mois = {
                    m: {
                        "montant": _part_reg,
                        "avancement": False,
                        "regularisation": True,
                    }
                    for m in _mois_reg
                }
        montant_total_historique = sum(
            v["montant"]
            for v in montants_par_mois.values()
        )
        if est_regularisation:
            montant_net = montant_total_historique
        else:
            montant_net = max(
                montant_total_historique - remise_recu, 0
            )

        dialogue = RecuDialog(
            student=self.student,
            montant=(
                f"{montant_net:,.0f} KMF".replace(",", " ")
            ),
            mois=(
                [
                    "Mois r\u00e9gularis\u00e9 : " + m + " (" + (
                        f"{montants_par_mois[m]['montant']:,.0f} KMF"
                        .replace(",", " ")
                    ) + ")"
                    for m in montants_par_mois
                ]
                if est_regularisation
                else list(montants_par_mois.keys())
            ),
            dates={},
            montant_total=montant_net,
            classe_nom=classe_nom,
            parent=self, modes_paiement=[
            m for m, c in (
                ("En Espèce", self.case_espece_form),
                ("Par chèque", self.case_cheque_form),
            ) if c.isChecked()
        ], utilisateur=_nom_utilisateur_connecte(self),
            remise=0.0 if est_regularisation else remise_recu,
            montants_par_mois=montants_par_mois,
    )
        dialogue.exec()

    def on_save(self):
        student_id = self.student.get("id")
        annee_id = self.annee_combo.currentData()
        classe_data = self.classe_combo.currentData()
        classe_id = (
            classe_data.get("id")
            if isinstance(classe_data, dict) else None
        )
        if not student_id or not annee_id or not classe_id:
            QMessageBox.warning(
                self, "Information",
                "Sélectionnez une année et une classe.",
            )
            return

        ecolage = self.lbl_ecolage.text()
        try:
            montant = float(
                ecolage.replace("KMF", "").replace(" ", "")
            )
        except ValueError:
            montant = 0.0

        try:
            remise = float(
                self.input_remise.text().strip() or 0
            )
        except (TypeError, ValueError):
            remise = 0.0

        coches = {
            mois for mois, cb in self.mois_cases.items()
            if cb.isChecked()
        }
        # Mois a enregistrer : non payes, ou deja payes mais
        # avec une date de paiement differente (nouveau paiement)
        nouveaux = set()
        for mois in coches:
            m_norm = self._normaliser_mois(mois)
            date_choisie = self.mois_dates[mois] \
                .date().toString("yyyy-MM-dd")
            date_stockee = getattr(
                self, "dates_paiement_mois", {}
            ).get(m_norm)
            if (
                m_norm not in self.mois_initiaux
                or date_choisie != date_stockee
            ):
                nouveaux.add(mois)
        retires = self.mois_initiaux - coches
        regularisation_active = bool(
            getattr(self, "chk_regularisation", None) is not None
            and self.chk_regularisation.isChecked()
        )
        mois_regularises = set()
        if regularisation_active:
            for mois in coches:
                if self._normaliser_mois(mois) in getattr(
                    self, "mois_avances", set()
                ):
                    mois_regularises.add(mois)
                    nouveaux.add(mois)
        nouveaux_normaux = nouveaux - mois_regularises
        dates_paiement = {
            mois: self.mois_dates[mois]
            .date().toString("yyyy-MM-dd")
            for mois in nouveaux_normaux
        }

        try:
            if nouveaux_normaux:
                mode_final = self.mode_combo.currentText()
                if any(
                    self._normaliser_mois(m) in getattr(
                        self, "mois_avances", set()
                    )
                    for m in nouveaux_normaux
                ):
                    mode_final = "Normal"
                self.settings_service.save_student_payments(
                    {
                        "student_id": int(student_id),
                        "school_year_id": int(annee_id),
                        "classe_id": int(classe_id),
                        "mois": sorted(nouveaux_normaux),
                        "dates_paiement": dates_paiement,
                        "montant": montant,
                        "remise": remise,
                        "mode_paiement": mode_final,
                    }
                )
            if mois_regularises:
                from datetime import date as _date_reg
                aujourd_hui_reg = _date_reg.today().isoformat()
                def _lire_label_reg(widget):
                    try:
                        return float(
                            widget.text()
                            .replace("KMF", "").replace(" ", "")
                            .replace("\xa0", "").replace(",", "")
                            .replace("\u202f", "")
                        )
                    except (ValueError, AttributeError):
                        return 0.0
                nb_reg = max(len(mois_regularises), 1)
                ecolage_mensuel_reg = _lire_label_reg(self.lbl_ecolage)
                avancement_reg = _lire_label_reg(self.lbl_avancement)
                total_net_reg = max(
                    ecolage_mensuel_reg * nb_reg - avancement_reg, 0.0
                )
                part_reg = total_net_reg / nb_reg
                self.settings_service.save_student_payments(
                    {
                        "student_id": int(student_id),
                        "school_year_id": int(annee_id),
                        "classe_id": int(classe_id),
                        "mois": sorted(mois_regularises),
                        "dates_paiement": {
                            mois: aujourd_hui_reg
                            for mois in mois_regularises
                        },
                        "montant": part_reg,
                        "remise": 0,
                        "mode_paiement": "Régularisation",
                        "regularisation": part_reg,
                    }
                )
            # Les mois decoches ne sont plus supprimes
            # automatiquement : un paiement reste en base.
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))
            return

        QMessageBox.information(
            self, "Succès", "Paiements enregistrés."
        )
        self._charger_paiements()


class StudentListView(QWidget):

    MOIS = [
        "Septembre", "Octobre",
        "Novembre", "Décembre",
        "Janvier", "Février",
        "Mars", "Avril",
        "Mai", "Juin",
    ]
    """Vue listant les élèves."""


    add_student_requested = Signal()
    edit_student_requested = Signal(object)
    back_requested = Signal()
    evaluations_requested = Signal(object)
    import_students_requested = Signal()
    import_photos_requested = Signal()
    export_excel_requested = Signal(object)
    export_pdf_requested = Signal(object)
    open_bulletin_module = Signal(str, str, str)  # (eleve_id, nom, prenom)
    open_notes_bimestre_module = Signal(str, str, str)  # (eleve_id, nom, prenom) ? NOUVEAU


    def __init__(
        self,
        api_client,
        parent: Optional[QWidget] = None,
        classes_autorisees: Optional[list] = None,
    ):
        super().__init__(parent)
        self.classes_autorisees = classes_autorisees


        self.api_client = api_client
        self.student_service = StudentService(
            api_client
        )


        self.students: List[
            Dict[str, Any]
        ] = []

        self.current_page = 1
        self.page_size = 100


        self.load_thread: Optional[
            LoadStudentsThread
        ] = None


        self.init_ui()
        self.load_students()
        self._maj_compteur_etat()


    # ========================================================
    # INTERFACE
    # ========================================================


    def init_ui(self):
        self.setStyleSheet(
            """
            QWidget {
                background-color: #f5f7fb;
            }


            QLineEdit {
                background-color: white;
                border: 1px solid #cbd5e1;
                border-radius: 7px;
                padding: 9px;
            }


            QTableWidget {
                background-color: white;
                border: 1px solid #d9dee8;
                border-radius: 8px;
                gridline-color: #e5e7eb;
            }


            QHeaderView::section {
                background-color: #000000;
                color: white;
                padding: 10px;
                border: none;
                font-weight: bold;
            }


            QPushButton {
                border-radius: 7px;
                padding: 9px 15px;
                font-weight: bold;
            }


            QPushButton#add {
                background-color: #000000;
                color: white;
            }


            QPushButton#import_excel {
                background-color: #16a34a;
                color: white;
            }


            QPushButton#import_photos {
                background-color: #0891b2;
                color: white;
            }


            QPushButton#export_excel {
                background-color: #16a34a;
                color: white;
            }


            QPushButton#export_pdf {
                background-color: #dc2626;
                color: white;
            }


            QPushButton#edit {
                background-color: #2563eb;
                color: white;
            }


            QPushButton#view {
                background-color: #0f766e;
                color: white;
            }


            QPushButton#refresh {
                background-color: #e5e7eb;
                color: #374151;
            }


            QPushButton#back {
                background-color: #e5e7eb;
                color: #374151;
            }


            QPushButton:disabled {
                background-color: #cbd5e1;
                color: #64748b;
            }
            """
        )


        title = QLabel(
            "Gestion des élèves"
        )
        title.setFont(
            QFont(
                "Segoe UI",
                24,
                QFont.Bold,
            )
        )
        title.setStyleSheet(
            "color: #000000;"
        )


        subtitle = QLabel(
            "Consultez, recherchez, ajoutez ou modifiez "
            "les dossiers des élèves."
        )
        subtitle.setStyleSheet(
            "color: #64748b;"
        )


        # ----------------------------------------------------
        # BARRE DE RECHERCHE ET BOUTONS PRINCIPAUX
        # ----------------------------------------------------


        top_layout = QHBoxLayout()


        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "Rechercher par matricule, nom, prnom, "
            "classe ou année scolaire..."
        )
        self.search_input.textChanged.connect(
            self.on_search_changed
        )

        from PySide6.QtCore import QTimer
        self.search_timer = QTimer(self)
        self.search_timer.setSingleShot(True)
        self.search_timer.setInterval(400)
        self.search_timer.timeout.connect(self.load_students)
        self._search_pending = False


        self.btn_add = QPushButton(
            "+ Ajouter un nouvel élève"
        )
        self.btn_add.setObjectName("add")
        self.btn_add.clicked.connect(
            self.add_student_requested.emit
        )


        self.btn_import_excel = QPushButton(
            "Importer une liste des élèves"
        )
        self.btn_import_excel.setObjectName(
            "import_excel"
        )
        self.btn_import_excel.clicked.connect(
            self.import_students_requested.emit
        )


        self.btn_import_photos = QPushButton(
            "Charger des photos des élèves"
        )
        self.btn_import_photos.setObjectName(
            "import_photos"
        )
        self.btn_import_photos.clicked.connect(
            self.import_photos_requested.emit
        )


        self.btn_export_excel = QPushButton(
            "📊 Exporter Excel"
        )
        self.btn_export_excel.setObjectName(
            "export_excel"
        )
        self.btn_export_excel.clicked.connect(
            self.on_export_excel
        )


        self.btn_export_pdf = QPushButton(
            "Aperçu liste PDF"
        )
        self.btn_export_pdf.setObjectName(
            "export_pdf"
        )
        self.btn_export_pdf.clicked.connect(
            self.on_export_pdf
        )

        self.btn_creer_cs = QPushButton(
            "Créer Un CS"
        )
        self.btn_creer_cs.setObjectName(
            "export_pdf"
        )
        self.btn_creer_cs.clicked.connect(
            self.creer_cs
        )

        self.btn_creer_cr = QPushButton(
            "Créer Un CR"
        )
        self.btn_creer_cr.setObjectName(
            "export_pdf"
        )
        self.btn_creer_cr.clicked.connect(
            self.creer_cr
        )


        self.btn_refresh = QPushButton(
            "🔄 Actualiser"
        )
        self.btn_refresh.setObjectName(
            "refresh"
        )
        self.btn_refresh.clicked.connect(
            self.load_students
        )


        top_layout.addWidget(
            self.search_input,
            1,
        )
        top_layout.addWidget(
            self.btn_refresh
        )

        self.btn_prev_page = QPushButton("◀")
        self.btn_prev_page.setObjectName("refresh")
        self.btn_prev_page.clicked.connect(
            self.on_prev_page
        )

        self.page_label = QLabel("Page 1")
        self.page_label.setStyleSheet(
            "color: #374151; font-weight: bold;"
        )

        self.btn_next_page = QPushButton("▶")
        self.btn_next_page.setObjectName("refresh")
        self.btn_next_page.clicked.connect(
            self.on_next_page
        )

        top_layout.addWidget(self.btn_prev_page)
        top_layout.addWidget(self.page_label)
        top_layout.addWidget(self.btn_next_page)

        # Boutons d'import masqus (fonctionnalits conserves)
        self.btn_import_excel.setVisible(False)
        self.btn_import_photos.setVisible(False)

        # Export / CS / CR aligns  droite
        top_layout.addStretch()
        top_layout.addWidget(
            self.btn_export_excel
        )
        top_layout.addWidget(
            self.btn_export_pdf
        )
        top_layout.addWidget(
            self.btn_creer_cs
        )
        top_layout.addWidget(
            self.btn_creer_cr
        )


        # ----------------------------------------------------
        # FILTRES AVANCÉS
        # ----------------------------------------------------


        filter_group = QGroupBox("Filtres avancés")
        filter_layout = QHBoxLayout(filter_group)


        self.filter_classe = QComboBox()
        self.filter_classe.addItem("Toutes les classes", None)
        self.filter_classe.setFixedWidth(200)


        self.filter_year = QComboBox()
        self.filter_year.addItem("Toutes les années", None)


        self.filter_sexe = QComboBox()
        self.filter_sexe.addItem("Tous les sexes", None)
        self.filter_sexe.setFixedWidth(150)
        self.filter_sexe.addItem("Masculin", "Masculin")
        self.filter_sexe.addItem("Féminin", "Féminin")


        # --- Filtre par Mois ---
        self.filter_mois = QComboBox()
        self.filter_mois.addItem("Tous les mois", None)
        for m in ["Septembre", "Octobre", "Novembre", "Décembre", "Janvier", "Février", "Mars", "Avril", "Mai", "Juin"]:
            self.filter_mois.addItem(m, m)
        self.filter_mois.currentIndexChanged.connect(self.filter_students)

        # --- Filtre Etat des eleves ---
        self.filter_etat = QComboBox()

        self.filter_etat.addItem(
            "Tous les États",
            None,
        )
        self.filter_etat.addItem(
            "Réglos",
            "reglo",
        )
        self.filter_etat.addItem(
            "Non réglos",
            "non_reglo",
        )

        self.filter_etat.currentIndexChanged.connect(
            self.filter_students
        )

        # --- Paire Classe ---
        paire_classe = QHBoxLayout()
        paire_classe.setSpacing(6)
        paire_classe.addWidget(QLabel("Classe :"))
        paire_classe.addWidget(self.filter_classe)

        # --- Paire Etat (sous Classe) ---
        paire_etat = QHBoxLayout()
        paire_etat.setSpacing(2)
        paire_etat.addWidget(QLabel("Mois :"))
        paire_etat.addWidget(self.filter_mois)
        paire_etat.addWidget(QLabel("État :"))
        paire_etat.addWidget(self.filter_etat)

        # Compteur : réglés (vert) / non réglés (rouge)
        self.label_compteur_etat = QLabel("")
        self.label_compteur_etat.setTextFormat(
            Qt.RichText
        )
        self.label_compteur_etat.setStyleSheet(
            "font-weight: bold; margin-left: 4px;"
        )
        paire_etat.addWidget(
            self.label_compteur_etat
        )
        self.filter_etat.currentIndexChanged.connect(
            self._maj_compteur_etat
        )

        colonne_classe_etat = QVBoxLayout()
        colonne_classe_etat.addLayout(
            paire_classe
        )
        # "État" dplac sur la ligne principale des filtres

        # --- Paire Annee ---
        paire_annee = QHBoxLayout()
        paire_annee.setSpacing(6)
        paire_annee.addWidget(QLabel("Ann\u00e9e :"))
        paire_annee.addWidget(self.filter_year)

        self.figer_annee = QCheckBox(
            "Figer l'ann\u00e9e"
        )

        self.figer_annee.setToolTip(
            "Conserve la s\u00e9lection de l'ann\u00e9e "
            "scolaire jusqu'au d\u00e9cochement"
        )

        paire_annee.addWidget(self.figer_annee)

        self.figer_annee.toggled.connect(
            self.on_figer_annee
        )

        # Restauration de l'etat sauvegarde
        settings = QSettings(
            "Enoumeco",
            "Enoumeco",
        )

        etat = settings.value(
            "filtres/figer_annee",
            False,
            type=bool,
        )

        self.figer_annee.setChecked(etat)

        # Sauvegarde a chaque changement
        self.figer_annee.toggled.connect(
            self.sauvegarder_figer_annee
        )

        # --- Paire Sexe ---
        paire_sexe = QHBoxLayout()
        paire_sexe.setSpacing(6)
        paire_sexe.addWidget(QLabel("Sexe :"))
        paire_sexe.addWidget(self.filter_sexe)

        filter_layout.addLayout(
            colonne_classe_etat
        )
        filter_layout.addStretch()
        filter_layout.addLayout(paire_annee)
        filter_layout.addStretch()
        filter_layout.addLayout(paire_sexe)

        self.lbl_mois_encours = QLabel(
            f"Paiement Mensuel : {(self.filter_mois.currentData() or self._nom_mois_precedent())}"
        )
        self.lbl_mois_encours.setStyleSheet(
            "border: 2px solid #17365d; border-radius: 6px;"
            "padding: 6px 14px; font-weight: bold;"
            "color: #000000; background-color: white;"
        )
        filter_layout.addWidget(self.lbl_mois_encours)

        # Masquer "Paiement Mensuel" sans le dsactiver
        self.lbl_mois_encours.setVisible(False)

        # Filtre "État" align  droite de la ligne
        filter_layout.addStretch()
        filter_layout.addLayout(paire_etat)


        # ----------------------------------------------------
        # BOUTONS D'ACTION
        # ----------------------------------------------------


        action_layout = QHBoxLayout()


        self.btn_view = QPushButton(
            "👁️ Voir la fiche"
        )
        self.btn_view.setObjectName(
            "view"
        )
        self.btn_view.setEnabled(False)
        self.btn_view.clicked.connect(
            self.view_selected_student
        )
        self.btn_view.setVisible(False)


        self.btn_edit = QPushButton(
            "✏️ Modifier l'élève"
        )
        self.btn_edit.setObjectName(
            "edit"
        )
        self.btn_edit.setEnabled(False)
        self.btn_edit.clicked.connect(
            self.edit_selected_student
        )

        self.btn_delete = QPushButton(
            "🗑️ Supprimer"
        )
        self.btn_delete.setObjectName(
            "delete"
        )
        self.btn_delete.setEnabled(False)
        self.btn_delete.clicked.connect(
            self.delete_selected_student
        )


        self.btn_bulletin = QPushButton(
            "📄 Bulletin"
        )
        self.btn_bulletin.setObjectName(
            "view"
        )
        self.btn_bulletin.setEnabled(False)
        self.btn_bulletin.clicked.connect(
            self.gerer_bulletin_eleve
        )


        action_layout.addWidget(
            self.btn_add
        )
        action_layout.addWidget(
            self.btn_view
        )
        action_layout.addWidget(
            self.btn_edit
        )

        self.btn_select_all = QPushButton(
            "☑️ Tout sélectionner"
        )
        self.btn_select_all.setObjectName(
            "refresh"
        )
        self.btn_select_all.setCheckable(True)
        self.btn_select_all.setChecked(True)
        self.btn_select_all.toggled.connect(
            self.basculer_selection_tous
        )

        action_layout.addWidget(
            self.btn_bulletin
        )

        self.btn_bulletins_multiples = QPushButton(
            "📄 Bulletins multiples"
        )
        self.btn_bulletins_multiples.setObjectName(
            "view"
        )
        self.btn_bulletins_multiples.clicked.connect(
            self.ouvrir_bulletins_multiples
        )
        action_layout.addWidget(
            self.btn_bulletins_multiples
        )

        self.btn_paiement = QPushButton(
            "💳 Paiement"
        )
        self.btn_paiement.setObjectName("view")
        self.btn_paiement.setEnabled(False)
        self.btn_paiement.clicked.connect(
            self.on_paiement_selected
        )
        action_layout.addWidget(self.btn_paiement)


        self.btn_etat_paiement = QPushButton("📊 Etat de paiement")
        self.btn_etat_paiement.setObjectName("view")
        self.btn_etat_paiement.clicked.connect(
            self.ouvrir_etat_paiements
        )
        action_layout.addWidget(self.btn_etat_paiement)

        self.btn_tresorerie = QPushButton("Trésorerie")
        self.btn_tresorerie.setObjectName("view")
        self.btn_tresorerie.clicked.connect(
            self.on_tresorerie
        )
        action_layout.addWidget(self.btn_tresorerie)

        self.btn_convocation = QPushButton(
        "Convocation"
        )
        self.btn_convocation.setObjectName(
            "view"
        )
        self.btn_convocation.setEnabled(False)
        self.btn_convocation.clicked.connect(
            self.on_convocation_selected
        )
        action_layout.addWidget(
            self.btn_convocation
        )
        action_layout.addWidget(
            self.btn_delete
        )
        action_layout.addWidget(
            self.btn_select_all
        )


        action_layout.addStretch()


        # ----------------------------------------------------
        # TABLEAU
        # ----------------------------------------------------


        self.table = QTableWidget()
        self.table.itemSelectionChanged.connect(
            self._maj_bouton_paiement
        )
        self.table.setColumnCount(12)
        self.table.setHorizontalHeaderLabels(
            [
                "N",
                "Photo",
                "Matricule",
                "Nom",
                "Prnom",
                "Date naissance",
                "Lieu naissance",
                "Sexe",
                "Classe",
                "Année scolaire",
                "Mode de paiement",
                # COLONNE CODE ELEVE
                "Code",
            ]
        )


        self.table.setSelectionBehavior(
            QTableWidget.SelectRows
        )
        self.table.setSelectionMode(
            QTableWidget.ExtendedSelection
        )
        self.table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        self.table.setAlternatingRowColors(
            True
        )
        self.table.verticalHeader().setVisible(
            False
        )

        # TABLE SCROLL HORIZONTAL + POLICES REDUITES
        from PySide6.QtWidgets import (
            QAbstractItemView,
            QHeaderView,
        )

        # Barre de dfilement horizontale
        self.table.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAsNeeded
        )
        self.table.setHorizontalScrollMode(
            QAbstractItemView.ScrollPerPixel
        )

        # Polices réduites des titres de colonnes
        self.table.setStyleSheet(
            self.table.styleSheet()
            + """
            QHeaderView::section {
                font-size: 9pt;
                font-weight: bold;
                padding: 4px;
            }
            QTableWidget {
                font-size: 10pt;
            }
            """
        )

        # Colonnes plus étroites
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            QHeaderView.Stretch
        )
        header.setStretchLastSection(True)
        header.setMinimumSectionSize(60)


        header = self.table.horizontalHeader()
        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeToContents,
        )

        # SCROLL HORIZONTAL ACTIF :
        # colonnes  largeur fixe (redimensionnables),
        # la barre horizontale apparaît ds que le
        # total dépasse la largeur de la fenêtre.
        for column in range(1, self.table.columnCount()):
            header.setSectionResizeMode(
                column,
                QHeaderView.Interactive,
            )
        header.setDefaultSectionSize(85)

        # LARGEURS LISIBLES
        import unicodedata

        def _normalise(titre):
            return "".join(
                c for c in unicodedata.normalize(
                    "NFD", titre
                )
                if unicodedata.category(c) != "Mn"
            ).lower().strip()

        for colonne in range(self.table.columnCount()):
            item = self.table.horizontalHeaderItem(colonne)
            if item is None:
                continue
            titre = _normalise(item.text())

            if "annee scolaire" in titre:
                self.table.setColumnWidth(colonne, 175)
            elif (
                "naissance" in titre
                and "lieu" not in titre
            ):
                self.table.setColumnWidth(colonne, 175)
            elif "mode de paiement" in titre:
                self.table.setColumnWidth(colonne, 190)


        self.table.itemSelectionChanged.connect(
            self.on_selection_changed
        )
        self.table.cellDoubleClicked.connect(
            self.on_double_click
        )
                # ----------------------------------------------------
        # BOUTON RETOUR
        # ----------------------------------------------------


        bottom_layout = QHBoxLayout()


        btn_back = QPushButton(
            "← Retour au tableau de bord"
        )
        btn_back.setObjectName("back")
        btn_back.clicked.connect(
            self.back_requested.emit
        )


        bottom_layout.addWidget(btn_back)
        bottom_layout.addStretch()


        # ----------------------------------------------------
        # ASSEMBLAGE
        # ----------------------------------------------------


        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(
            25,
            25,
            25,
            25,
        )
        main_layout.setSpacing(10)


        # Titre centré : le cadre s'ajuste à la
        # largeur du texte, pas  celle de la fenêtre
        logo_label = QLabel()
        logo_label.setStyleSheet("background: transparent;")
        logo_path = os.path.join(
            os.path.dirname(
                os.path.dirname(os.path.abspath(__file__))
            ),
            "assets", "images", "logo Enoumeco.png",
        )
        if os.path.exists(logo_path):
            pixmap = QPixmap(logo_path)
            if not pixmap.isNull():
                logo_label.setPixmap(
                    pixmap.scaled(
                        100, 100,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )

        logo_label_droit = QLabel()
        logo_label_droit.setStyleSheet("background: transparent;")
        logo_label_droit.setAlignment(Qt.AlignVCenter)
        logo_label_droit.setContentsMargins(0, 0, 0, 0)
        logo_path_droit = os.path.join(
            os.path.dirname(__file__), "..",
            "assets", "images",
            "logo_arabe_transparent.png",
        )
        if os.path.exists(logo_path_droit):
            pixmap_droit = QPixmap(
                logo_path_droit
            )
            if not pixmap_droit.isNull():
                logo_label_droit.setPixmap(
                    pixmap_droit.scaled(
                        100, 100,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )

        logo_label.setAlignment(Qt.AlignVCenter)
        logo_label.setContentsMargins(190, 0, 0, 0)

        titre_ligne = QHBoxLayout()
        titre_ligne.addWidget(logo_label)
        titre_ligne.addSpacing(76)
        titre_ligne.addWidget(title)
        titre_ligne.addSpacing(76)
        titre_ligne.addWidget(logo_label_droit)
        main_layout.addLayout(titre_ligne)

        # Titre centré, majuscules, gras,
        # bordure double 2pt, texte bleu, fond blanc
        title.setText("GESTION DES ÉLÈVES")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet(
            "font-family: 'Berlin Sans FB Demi';"
            "font-size: 40pt;"
            "font-weight: bold;"
            "color: #0f766e;"
            "background: transparent;"
            "border-left: 2pt double green;"
            "border-right: 2pt double green;"
            "padding: 2px 8px;"
        )
        main_layout.addWidget(subtitle)
        main_layout.addSpacing(8)
        main_layout.addLayout(top_layout)
        main_layout.addWidget(filter_group)

        self.total_label = QLabel(
            "Total : —"
        )
        self.total_label.setStyleSheet(
            "color: #000000; font-weight: bold;"
            " font-size: 13px; padding: 4px;"
        )
        # Ligne "Total" supprimée de l'affichage
        self.total_label.setVisible(False)
        main_layout.addLayout(action_layout)
        main_layout.addWidget(self.table)
        main_layout.addLayout(bottom_layout)


    # ========================================================
    # CHARGEMENT
    # ========================================================


    def load_students(self):
        # Si un thread est encore en cours, on ne relance pas
        if hasattr(self, "load_thread") and self.load_thread is not None:
            try:
                if self.load_thread.isRunning():
                    self._search_pending = True
                    return
            except RuntimeError:
                # Objet C++ déjà dtruit
                self.load_thread = None


        self.set_loading_state(True)


        # On recrée systématiquement un nouveau thread
        self.load_thread = LoadStudentsThread(
                self.student_service,
                page=self.current_page,
                limit=self.page_size,
                search=self.search_input.text().strip() or None,
                classe_id=self.filter_classe.currentData(),
                classe_ids=self._classe_ids_requete(),
                school_year_id=self.filter_year.currentData(),
                parent=self,
            )


        self.load_thread.finished.connect(
            self.on_students_loaded
        )
        self.load_thread.finished.connect(
            self.on_page_loaded
        )
        self.load_thread.finished.connect(
            self.on_load_finished
        )
        self.load_thread.error.connect(
            self.on_load_error
        )
        self.load_thread.finished.connect(
            self.load_thread.deleteLater
        )
        self.load_thread.error.connect(
            self.load_thread.deleteLater
        )


        self.load_thread.start()


    def on_students_loaded(
        self,
        students: List[Dict[str, Any]],
    ):
        self.students = students
        self.set_loading_state(False)
        self._charger_paiements_mois_courant()
        self.populate_filters()
        self.filter_students()


    def on_load_error(
        self,
        message: str,
    ):
        self.set_loading_state(False)


        QMessageBox.critical(
            self,
            "Erreur",
            (
                "Impossible de charger la liste "
                "des élèves.\n\n"
                + message
            ),
        )


    def set_loading_state(
        self,
        loading: bool,
    ):
        self.btn_refresh.setEnabled(
            not loading
        )
        self.btn_add.setEnabled(
            not loading
        )
        self.btn_import_excel.setEnabled(
            not loading
        )
        self.btn_import_photos.setEnabled(
            not loading
        )
        self.btn_export_excel.setEnabled(
            not loading
        )
        self.btn_export_pdf.setEnabled(
            not loading
        )
        self.search_input.setEnabled(
            not loading
        )


        if loading:
            self.btn_view.setEnabled(False)
            self.btn_edit.setEnabled(False)
            self.btn_delete.setEnabled(False)
            self.btn_bulletin.setEnabled(False)
        else:
            self.on_selection_changed()


    # ========================================================
    # FILTRES
    # ========================================================


    def sauvegarder_figer_annee(
        self,
        cocher,
    ):
        """Sauvegarde l'etat de la case
        Figer l'annee entre les sessions."""

        settings = QSettings(
            "Enoumeco",
            "Enoumeco",
        )

        settings.setValue(
            "filtres/figer_annee",
            cocher,
        )

    def on_figer_annee(
        self,
        cocher,
    ):
        """Verrouille ou deverrouille le filtre
        Annee selon l'etat de la case."""

        self.filter_year.setEnabled(
            not cocher
        )

        # Rafraichir l'affichage de la colonne
        # Annee scolaire (seulement si le tableau
        # existe deja, sinon on est au demarrage)
        if hasattr(self, "table"):
            self.filter_students()

    def _classes_enseignant_map(self):
        cache = getattr(self, "_map_classes_ens", None)
        if cache:
            return cache
        autorisees = {
            str(n).strip().casefold()
            for n in (getattr(self, "classes_autorisees", None) or [])
        }
        resultat = {}
        if not autorisees:
            return resultat
        try:
            classes = self.api_client.request(
                "GET", "/api/classes", authenticated=True
            ) or []
        except Exception:
            return {}
        for c in sorted(classes, key=lambda x: str(x.get("nom", ""))):
            nom = str(c.get("nom", "")).strip()
            if nom.casefold() in autorisees and c.get("id") is not None:
                resultat[nom] = c.get("id")
        self._map_classes_ens = resultat
        return resultat

    def _classe_ids_requete(self):
        mapping = self._classes_enseignant_map()
        if not mapping:
            return None
        if self.filter_classe.currentData() is not None:
            return None
        return ",".join(str(i) for i in mapping.values())

    def populate_filters(self):
        # Remplir les filtres de classe et année
        classes = {}
        years = {}


        for student in self.students:
            classe = self.get_class_name(student)
            year = self.get_school_year_name(student)


            if classe and classe != "Non renseignée":
                classes.setdefault(
                    classe,
                    student.get("classe", {}).get("id")
                    if isinstance(student.get("classe"), dict)
                    else student.get("classe_id"),
                )


            if year and year != "Non renseignée":
                years.setdefault(
                    year,
                    student.get("school_year", {}).get("id")
                    if isinstance(student.get("school_year"), dict)
                    else student.get("school_year_id"),
                )


        # Sauvegarder la sélection actuelle
        current_classe = self.filter_classe.currentData()
        current_year = self.filter_year.currentData()


        # Remplir les combos (signaux bloqués : pas de rechargement en boucle)
        self.filter_classe.blockSignals(True)
        self.filter_year.blockSignals(True)
        self.filter_classe.clear()
        self.filter_classe.addItem("Toutes les classes", None)


        for classe in sorted(classes):
            self.filter_classe.addItem(classe, classes[classe])
        autorisees = getattr(self, "classes_autorisees", None)
        mapping = self._classes_enseignant_map() if autorisees else {}
        if mapping:
            self.filter_classe.clear()
            if len(mapping) > 1:
                self.filter_classe.addItem("Mes classes", None)
            for nom, cid in mapping.items():
                self.filter_classe.addItem(nom, cid)


        self.filter_year.clear()
        self.filter_year.addItem("Toutes les années", None)


        for year in sorted(years):
            self.filter_year.addItem(year, years[year])


        # Restaurer l'annee sauvegardee
        settings = QSettings(
            "Enoumeco",
            "Enoumeco",
        )

        annee_sauvegardee = settings.value(
            "filtres/annee",
        )

        if annee_sauvegardee:
            index_annee = (
                self.filter_year.findData(
                    annee_sauvegardee
                )
            )

            if index_annee >= 0:
                self.filter_year.setCurrentIndex(
                    index_annee
                )


        # Restaurer la sélection
        if current_classe is not None:
            index = self.filter_classe.findData(current_classe)
            if index >= 0:
                self.filter_classe.setCurrentIndex(index)


        if current_year is not None:
            index = self.filter_year.findData(current_year)
            if index >= 0:
                self.filter_year.setCurrentIndex(index)


        # Connecter les signaux (une seule fois)
        if not getattr(self, "_filtres_connectes", False):
            self.filter_classe.currentIndexChanged.connect(
                self.on_filter_serveur_changed
            )
            self.filter_year.currentIndexChanged.connect(
                self.on_filter_serveur_changed
            )
            self.filter_sexe.currentIndexChanged.connect(
                self.filter_students
            )
            self._filtres_connectes = True

        self.filter_classe.blockSignals(False)
        self.filter_year.blockSignals(False)


    # ========================================================
    # FILTRE
    # ========================================================


    def basculer_selection_tous(self, coche):
        if coche:
            self.table.selectAll()
        else:
            self.table.clearSelection()

    def select_all_students(self):
        """Sélectionne toutes les lignes visibles du tableau."""
        self.table.selectAll()

    def on_filter_serveur_changed(self):
        """Filtre classe/année : rechargement serveur, retour page 1."""
        self.current_page = 1
        self.load_students()

    def on_search_changed(self):
        """Anti-rebond : la recherche démarre 400 ms aprs la dernire frappe."""
        self.current_page = 1
        self.search_timer.start()

    def on_prev_page(self):
        if self.current_page > 1:
            self.current_page -= 1
            self.load_students()

    def on_next_page(self):
        self.current_page += 1
        self.load_students()

    def on_load_finished(self):
        """Relance la recherche si une frappe est arrivée pendant le chargement."""
        if getattr(self, "_search_pending", False):
            self._search_pending = False
            self.load_students()

    def on_page_loaded(self):
        """Met à jour les contrôles de pagination."""
        total = getattr(
            self.load_thread, "total", None
        )
        if total is not None:
            self.total_label.setText(
                "Total : "
                + str(total)
                + " élève(s)"
            )
        self.page_label.setText(
            "Page " + str(self.current_page)
        )
        self.btn_prev_page.setEnabled(
            self.current_page > 1
        )
        self.btn_next_page.setEnabled(
            getattr(self.load_thread, "has_more", False)
        )

    def filter_students(self):
        filter_etat_check = self.filter_etat.currentData()
        if filter_etat_check and self.page_size < 500:
            self.page_size = 500
            self.load_students()
            return
        if not filter_etat_check and self.page_size >= 500:
            self.page_size = 100
            self.load_students()
            return
        search = (
            self.search_input
            .text()
            .strip()
            .lower()
        )


        # Récupérer les filtres
        filter_classe = self.filter_classe.currentData()
        filter_year = self.filter_year.currentData()
        filter_sexe = self.filter_sexe.currentData()

        # Persister l'annee selectionnee
        settings = QSettings(
            "Enoumeco",
            "Enoumeco",
        )

        settings.setValue(
            "filtres/annee",
            filter_year,
        )


        filtered = []


        for student in self.students:
            # Appliquer les filtres
            if filter_classe:
                if student.get("classe_id") != filter_classe:
                    continue


            if filter_year:
                if student.get("school_year_id") != filter_year:
                    continue


            if filter_sexe:
                student_sexe = student.get("sexe", "")
                if student_sexe != filter_sexe:
                    continue

            # Filtre Etat des eleves
            filter_etat = (
                self.filter_etat.currentData()
            )

            if filter_etat:
                mois_affiche = (
                    (self.filter_mois.currentData() or self._nom_mois_precedent())
                )

                nom_mois = (
                    mois_affiche.split(" ")[0]
                )

                mois_norm = (
                    self._normaliser_mois_texte(
                        nom_mois
                    )
                )

                payes = (
                    self._mois_payes_eleve(
                        student
                    )
                )

                en_regle = (
                    mois_norm in payes
                )

                if (
                    filter_etat == "reglo"
                    and not en_regle
                ):
                    continue

                if (
                    filter_etat == "non_reglo"
                    and en_regle
                ):
                    continue


            # Appliquer la recherche textuelle
            values = [
                student.get(
                    "matricule",
                    "",
                ),
                student.get(
                    "nom",
                    "",
                ),
                student.get(
                    "prenom",
                    "",
                ),
                student.get(
                    "telephone_parent_a",
                    "",
                ),
                student.get(
                    "telephone_parent_b",
                    "",
                ),
                # HISTORIQUE CLASSE ANNEE EXACT
                # CODE ACTIF AFFICHAGE
                (
                    student["code_actif"]["classe"]
                    if student.get("code_actif")
                    else " ; ".join(
                        student.get(
                            "classes_historique"
                        ) or []
                    )
                ),
                # HISTORIQUE CLASSE ANNEE EXACT
                # CODE ACTIF AFFICHAGE
                (
                    student["code_actif"]["annee"]
                    if student.get("code_actif")
                    else " ; ".join(
                        student.get(
                            "annees_historique"
                        ) or []
                    )
                ),
                student.get("mode_paiement") or "—",
            ]


            text = " ".join(
                str(value or "")
                for value in values
            ).lower()


            if not search or search in text:
                filtered.append(student)


        self.populate_table(filtered)


    # ========================================================
    # FORMATTAGE
    # ========================================================


    @staticmethod
    def format_date(value: Any) -> str:
        if not value:
            return ""


        # value est attendu au format "YYYY-MM-DD"
        text = str(value)[:10]
        try:
            parts = text.split("-")
            if len(parts) == 3:
                return f"{parts[2]}/{parts[1]}/{parts[0]}"
        except Exception:
            pass
        return text


    @staticmethod
    def get_class_name(
        student: Dict[str, Any],
    ) -> str:
        classe = student.get("classe")


        if isinstance(classe, dict):
            name = classe.get("nom")


            if name:
                return str(name)


        if (
            isinstance(classe, str)
            and classe.strip()
        ):
            return classe


        classe_name = student.get(
            "classe_nom"
        )


        if classe_name:
            return str(classe_name)


        classe_id = student.get(
            "classe_id"
        )


        if classe_id:
            return f"Classe #{classe_id}"


        return "Non renseignée"


    @staticmethod
    def get_school_year_name(
        student: Dict[str, Any],
    ) -> str:
        school_year = student.get(
            "school_year"
        )


        if isinstance(school_year, dict):
            label = school_year.get(
                "libelle"
            )


            if label:
                return str(label)


        if (
            isinstance(school_year, str)
            and school_year.strip()
        ):
            return school_year


        label = student.get(
            "school_year_libelle"
        )


        if label:
            return str(label)


        school_year_id = student.get(
            "school_year_id"
        )


        if school_year_id:
            return f"Année #{school_year_id}"


        return "Non renseignée"


    # ========================================================
    # TABLEAU
    # ========================================================


    def formater_annees_affichage(
        self,
        student,
    ):
        """Colonne Année :
        - 2 codes ou plus dans la colonne Code
          ? historique (ex : 25/26, 26/27)
        - 1 seul code
          ? année au format AAAA/AAAA (ex : 2026/2027)."""

        def _formater(annee):
            annee = str(annee or "").strip()
            m = re.match(
                r"^(\d{2})/(\d{2})$",
                annee,
            )
            if m:
                a1, a2 = m.groups()
                return f"20{a1}/20{a2}"
            return annee

        # Codes réellement affichés dans la colonne Code
        if student.get("code_actif"):
            codes = [student["code_actif"].get("code")]
        else:
            codes = student.get("codes_historique") or (
                [student.get("code")]
                if student.get("code")
                else []
            )
        codes = [c for c in codes if c]

        # Rgle : 2 codes ou plus ? historique
        if len(codes) >= 2:
            return " ; ".join(
                student.get("annees_historique") or []
            )

        # Code unique : année  afficher
        figee = getattr(self, "figer_annee", None)
        if figee and figee.isChecked():
            # Libellé de l'année sélectionnée (pas l'id)
            annee = self.filter_year.currentText()
        elif student.get("code_actif"):
            annee = student["code_actif"].get("annee")
        else:
            historique = student.get("annees_historique") or []
            annee = historique[0] if historique else ""

        return _formater(annee)

    @staticmethod
    def _normaliser_mois_texte(
        texte,
    ):
        """Normalise un nom de mois pour la
        comparaison (minuscules, sans accents)."""

        texte = str(texte or "").strip().lower()

        remplacements = {
            "": "e",
            "": "e",
            "": "e",
            "": "e",
            "": "a",
            "": "a",
            "": "i",
            "": "i",
            "": "o",
            "": "o",
            "": "u",
            "": "u",
            "": "u",
            "": "c",
        }

        for accent, sans_accent in (
            remplacements.items()
        ):
            texte = texte.replace(
                accent,
                sans_accent,
            )

        return texte

    def _mois_payes_eleve(
        self,
        student,
    ):
        """Mois payés (normalisés) depuis un cache global :
        1 appel API par année scolaire, pas par élève."""

        student_id = student.get("id")
        annee_id = (
            student.get("school_year_id")
            or self.filter_year.currentData()
        )

        if not hasattr(self, "_paiements_par_annee"):
            self._paiements_par_annee = {}

        if annee_id not in self._paiements_par_annee:
            try:
                from services.settings_service import SettingsService
                service = SettingsService(self.api_client)
                paiements = service.get_student_payments(
                    school_year_id=annee_id
                )
            except Exception as e:
                paiements = []

            # Gérer les réponses API de type dict
            if isinstance(paiements, dict):
                paiements = (
                    paiements.get("items")
                    or paiements.get("data")
                    or paiements.get("results")
                    or []
                )
            if not isinstance(paiements, list):
                paiements = []

            cache_annee = {}
            for paiement in paiements:
                if paiement.get("mode_paiement") == "Avancement":
                    continue
                sid = paiement.get("student_id")
                mois = paiement.get("mois")
                if sid is not None and mois:
                    cache_annee.setdefault(sid, set()).add(
                        self._normaliser_mois_texte(mois)
                    )
            self._paiements_par_annee[annee_id] = cache_annee

        return self._paiements_par_annee.get(annee_id, {}).get(
            student_id, set()
        )

    def populate_table(
        self,
        students: List[Dict[str, Any]],
    ):
        self.table.setRowCount(0)

        self._liste_eleves_affichee = list(
            students
        )

        # Cache des paiements pour ce remplissage
        self._cache_paiements_table = {}


        for row, student in enumerate(students):
            self.table.insertRow(row)

            numero_item = QTableWidgetItem(
                str(row + 1)
            )
            numero_item.setTextAlignment(
                Qt.AlignCenter
            )
            self.table.setItem(
                row,
                0,
                numero_item,
            )


            photo_label = QLabel()
            photo_label.setFixedSize(
                50,
                60,
            )
            photo_label.setAlignment(
                Qt.AlignCenter
            )
            photo_label.setStyleSheet(
                """
                QLabel {
                    background-color: #f1f5f9;
                    border: 1px dashed #000000;
                    border-radius: 4px;
                    color: #000000;
                    font-size: 20px;
                }
                """
            )


            photo = student.get("photo")


            if photo:
                self.load_student_photo(
                    photo_label,
                    photo,
                )
            else:
                photo_label.setText("📷")


            self.table.setCellWidget(
                row,
                1,
                photo_label,
            )


            values = [
                student.get(
                    "matricule",
                    "",
                ),
                student.get(
                    "nom",
                    "",
                ),
                student.get(
                    "prenom",
                    "",
                ),
                self.format_date(
                    student.get(
                        "date_naissance"
                    )
                ),
                student.get(
                    "lieu_naissance",
                    "",
                ),
                student.get(
                    "sexe",
                    "",
                ),
                # CLASSE : code actif sinon historique
                (
                    student["code_actif"]["classe"]
                    if student.get("code_actif")
                    else " ; ".join(
                        student.get(
                            "classes_historique"
                        ) or []
                    )
                ),
                # ANNEE : code actif sinon historique
                self.formater_annees_affichage(
                    student
                ),
                student.get("mode_paiement") or "Normal",
                # COLONNE CODE ELEVE
                (
                    student["code_actif"]["code"]
                    if student.get("code_actif")
                    else " ; ".join(
                        student.get(
                            "codes_historique"
                        )
                        or (
                            [student.get("code")]
                            if student.get("code")
                            else []
                        )
                    )
                ),
                # REMPLISSAGE CODE ELEVE
                student.get(
                    "code",
                    "",
                ),
            ]


            for column, value in enumerate(values):
                item = QTableWidgetItem(
                    str(value or "")
                )
                item.setTextAlignment(
                    Qt.AlignCenter
                )


                self.table.setItem(
                    row,
                    column + 2,
                    item,
                )

            # Couleur de la ligne : vert si le mois
            # qui precede le mois affiche est paye
            mois_affiche = (
                (self.filter_mois.currentData()
                 or self._nom_mois_precedent())
            )
            nom_mois = mois_affiche.split(" ")[0]
            if nom_mois in self.MOIS:
                idx = self.MOIS.index(nom_mois)
            else:
                idx = 0
            if idx > 0:
                mois_precedent = self.MOIS[idx - 1]
            else:
                mois_precedent = None
            payes = self._mois_payes_eleve(
                student
            )
            if (mois_precedent is None
                    or self._normaliser_mois_texte(
                        mois_precedent
                    ) in payes):
                couleur = QColor("#d1fae5")
            else:
                couleur = QColor("#fee2e2")

            for col in range(
                self.table.columnCount()
            ):
                it = self.table.item(row, col)

                if it:
                    it.setBackground(couleur)


            identifier_item = self.table.item(
                row,
                2,
            )


            if identifier_item is not None:
                identifier_item.setData(
                    Qt.UserRole,
                    student.get("id"),
                )


            self.table.setRowHeight(
                row,
                65,
            )


    # ========================================================
    # PHOTOS
    # ========================================================


    def build_photo_url(
        self,
        photo_path: Any,
    ) -> Optional[str]:
        if not photo_path:
            return None


        path = str(photo_path)


        if (
            path.startswith("http://")
            or path.startswith("https://")
        ):
            return path


        base_url = (
            self.api_client.base_url.rstrip("/")
        )


        if path.startswith("/"):
            return base_url + path


        if path.startswith("uploads/"):
            return base_url + "/" + path


        return (
            base_url
            + "/uploads/students/"
            + Path(path).name
        )


    def load_student_photo(
        self,
        label: QLabel,
        photo_path: Any,
    ):
        """Affiche la photo depuis le cache ; télécharge en arrière-plan sinon."""
        try:
            url = self.build_photo_url(photo_path)

            if not url:
                label.setText("📷")
                return

            cache = getattr(self, "_photos_cache", None)
            if cache is None:
                cache = self._photos_cache = {}

            donnees = cache.get(url)
            if donnees is not None:
                self._appliquer_photo(label, donnees)
                return

            # Placeholder immédiat, téléchargement asynchrone
            label.setText("📷")

            from PySide6.QtCore import QRunnable, QThreadPool, QObject, Signal

            if not hasattr(self, "_photo_signals"):
                class _PhotoSignals(QObject):
                    chargee = Signal(str, bytes)

                self._photo_signals = _PhotoSignals()
                self._photo_signals.chargee.connect(
                    self._on_photo_chargee
                )

            if not hasattr(self, "_photo_labels_par_url"):
                self._photo_labels_par_url = {}

            self._photo_labels_par_url.setdefault(url, []).append(label)

            vue = self

            class _PhotoLoader(QRunnable):
                def run(self):
                    try:
                        reponse = vue.api_client.client.get(url)
                        if reponse.status_code == 200 and reponse.content:
                            vue._photos_cache[url] = reponse.content
                            vue._photo_signals.chargee.emit(url, reponse.content)
                    except Exception:
                        pass

            QThreadPool.globalInstance().start(_PhotoLoader())

        except Exception:
            label.setText("📷")

    def _appliquer_photo(self, label, donnees):
        try:
            pixmap = QPixmap()
            if pixmap.loadFromData(donnees):
                label.setPixmap(
                    pixmap.scaled(
                        label.size(),
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )
            else:
                label.setText("📷")
        except Exception:
            label.setText("📷")

    def _on_photo_chargee(self, url, donnees):
        labels = getattr(self, "_photo_labels_par_url", {}).get(url, [])
        for label in labels:
            try:
                self._appliquer_photo(label, donnees)
            except RuntimeError:
                pass
        self._photo_labels_par_url[url] = []

    def _maj_bouton_paiement(self):
        if hasattr(self, "btn_convocation"):
            self.btn_convocation.setEnabled(
                self.get_selected_student()
                is not None
            )

        if hasattr(self, "btn_paiement"):
            self.btn_paiement.setEnabled(
                self.get_selected_student() is not None
            )

    def _eleves_selectionnes(self):
        """Retourne les eleves selectionnes
        (lignes uniques) dans la table."""

        eleves = []
        vus = set()

        for item in self.table.selectedItems():
            row = item.row()

            if row in vus:
                continue

            vus.add(row)

            student = self.get_student_at_row(
                row
            )

            if student:
                eleves.append(student)

        return eleves

    def get_student_at_row(
        self,
        row,
    ):
        """Retrouve l'eleve d'une ligne donnee
        en comparant le matricule."""

        if row < 0:
            return None

        item = self.table.item(row, 2)

        if not item:
            return None

        matricule = item.text()

        for student in self.students:
            if str(
                student.get("matricule", "")
            ) == matricule:
                return student

        return None

    def _ecolage_eleve(
        self,
        student,
    ):
        """Calcule l'ecolage mensuel d'un eleve
        a partir des regles et de sa remise."""

        from services.settings_service import (
            SettingsService,
        )

        try:
            service = SettingsService(
                self.api_client
            )

            regles = (
                service.get_ecolage_rules()
            )
        except Exception:
            regles = []

        classe_id = student.get("classe_id")

        if not classe_id:
            code_actif = (
                student.get("code_actif")
                or {}
            )

            classe_id = code_actif.get(
                "classe_id"
            )

        try:
            montant_final = float(
                student.get("ecolage_final") or 0
            )
        except (TypeError, ValueError):
            montant_final = 0.0

        mode = (
            student.get("mode_paiement")
            or "Normal"
        )

        if montant_final <= 0:
            base = 0.0
            for regle in regles:
                if (
                    regle.get("classe_id")
                    == classe_id
                    and regle.get("mode_paiement")
                    == mode
                ):
                    base = float(
                        regle.get("montant") or 0
                    )
                    break

            if base <= 0:
                for regle in regles:
                    if (
                        regle.get("classe_id")
                        == classe_id
                        and regle.get("mode_paiement")
                        == "Normal"
                    ):
                        base = float(
                            regle.get("montant") or 0
                        )
                        break

            if str(
                student.get("remise_50", "")
            ).lower() in ("true", "1", "yes"):
                base = base / 2

            garderie = 0.0
            if str(
                student.get("garderie_inclus", "")
            ).lower() in ("true", "1", "yes"):
                garderie = float(
                    student.get("garderie") or 0
                )

            coranique = 0.0
            if str(
                student.get("coranique_inclus", "")
            ).lower() in ("true", "1", "yes"):
                coranique = 3500.0

            montant_final = max(
                base + garderie + coranique,
                0,
            )

        return montant_final

    def _mois_impayes_avant(
        self,
        student,
    ):
        """Mois non coches strictement avant
        le mois affiche (Paiement Mensuel)."""

        mois_affiche = (
            self._nom_mois_courant()
        )

        nom_mois_affiche = (
            mois_affiche.split(" ")[0]
        )

        if nom_mois_affiche not in self.MOIS:
            return []

        index_affiche = self.MOIS.index(
            nom_mois_affiche
        )

        payes = self._mois_payes_eleve(
            student
        )

        impayes = []

        for mois in self.MOIS[:index_affiche]:
            if (
                self._normaliser_mois_texte(
                    mois
                )
                not in payes
            ):
                impayes.append(mois)

        return impayes

    def _maj_compteur_etat(self):
        """Compteur : réglés (vert) / non réglés (rouge),
        calculés sur tous les élèves de la base."""
        try:
            eleves = []
            page = 1
            while True:
                lot = (
                    self.student_service
                    .get_all_students(
                        page=page,
                        limit=100,
                    )
                )
                if (
                    not isinstance(lot, list)
                    or not lot
                ):
                    break
                eleves.extend(lot)
                if len(lot) < 100:
                    break
                page += 1

            mois_affiche = (
                (self.filter_mois.currentData() or self._nom_mois_precedent())
            )
            nom_mois = mois_affiche.split(" ")[0]
            mois_norm = (
                self._normaliser_mois_texte(nom_mois)
            )

            # Appliquer les autres filtres
            # (Classe, Année, Sexe) comme la liste
            filter_classe = (
                self.filter_classe.currentData()
            )
            filter_year = (
                self.filter_year.currentData()
            )
            filter_sexe = (
                self.filter_sexe.currentData()
            )

            regles = 0
            non_regles = 0
            for student in eleves:
                if filter_classe:
                    if student.get(
                        "classe_id"
                    ) != filter_classe:
                        continue
                if filter_year:
                    if student.get(
                        "school_year_id"
                    ) != filter_year:
                        continue
                if filter_sexe:
                    if student.get(
                        "sexe", ""
                    ) != filter_sexe:
                        continue
                payes = self._mois_payes_eleve(
                    student
                )
                if mois_norm in payes:
                    regles += 1
                else:
                    non_regles += 1

            etat = self.filter_etat.currentData()
            if etat == "reglo":
                texte = (
                    '<span style="color:#16a34a;'
                    f'font-weight:bold;">{regles}</span>'
                )
            elif etat == "non_reglo":
                texte = (
                    '<span style="color:#dc2626;'
                    f'font-weight:bold;">{non_regles}</span>'
                )
            else:
                texte = (
                    '<span style="color:#16a34a;'
                    f'font-weight:bold;">{regles}</span>'
                    '<span style="color:#1f2937;">/</span>'
                    '<span style="color:#dc2626;'
                    f'font-weight:bold;">{non_regles}</span>'
                )
            self.label_compteur_etat.setText(texte)
        except Exception:
            pass

    def on_convocation_selected(
        self,
    ):
        tout_selectionne = (
            getattr(self, "btn_select_all", None) is not None
            and self.btn_select_all.isChecked()
        )

        if not tout_selectionne:
            eleve = self.get_selected_student()
            if not eleve:
                QMessageBox.warning(
                    self,
                    "Aucune s\u00e9lection",
                    "S\u00e9lectionnez un \u00e9l\u00e8ve "
                    "dans la table GESTION DES ELEVES.",
                )
                return
            self._generer_convocations([eleve])
            return

        """Génère les convocations pour
        toute la liste affichée."""

        # Récupérer TOUS les élèves de la base
        # (pagination automatique, 100 par page)
        eleves = []
        page = 1
        while True:
            try:
                lot = self.student_service.get_all_students(
                    page=page,
                    limit=100,
                )
            except Exception as error:
                QMessageBox.critical(
                    self, "Erreur",
                    "Impossible de charger les élèves : "
                    + str(error),
                )
                return
            if isinstance(lot, dict):
                lot = (
                    lot.get("students")
                    or lot.get("eleves")
                    or lot.get("data")
                    or lot.get("items")
                    or []
                )
            if not isinstance(lot, list) or not lot:
                break
            eleves.extend(lot)
            if len(lot) < 100:
                break
            page += 1

        # Uniquement les élèves NON RÉGLÉS (rouge) :
        # ceux qui ont au moins un mois impayé
        eleves = [
            e for e in eleves
            if self._mois_impayes_avant(e)
        ]

        if not eleves:
            QMessageBox.warning(
                self,
                "Liste vide",
                "Aucun élève à convocationner.",
            )
            return

        self._generer_convocations(eleves)

    def _generer_convocations(
        self,
        eleves,
    ):
        """Genere le PDF A4 des convocations."""

        from datetime import date

        # Apercu avant impression :
        # visualisation, impression ou export PDF

        aujourd_hui = date.today()

        mois_courant = (
            self._nom_mois_courant()
        )

        annee_courante = aujourd_hui.year

        document = QTextDocument()

        html = """
        <html>
        <body>
        """

        from pathlib import Path

        import sys

        base_assets = Path(
            getattr(
                sys,
                "_MEIPASS",
                Path(__file__).resolve().parent.parent,
            )
        )
        dossier_images = (
            base_assets / "assets" / "images"
        )
        logo_path = (
            dossier_images
            / "logo_enoumeco_transparent.png"
        )
        logo_arabe_path = (
            dossier_images
            / "logo_arabe_transparent.png"
        )

        logo_uri = (
            logo_path.as_uri()
            if logo_path.is_file()
            else ""
        )
        logo_arabe_uri = (
            logo_arabe_path.as_uri()
            if logo_arabe_path.is_file()
            else ""
        )

        from PySide6.QtWidgets import (
            QProgressDialog, QApplication,
        )

        progression = QProgressDialog(
            "Generation des convocations...",
            "Annuler",
            0,
            len(eleves),
            self,
        )
        progression.setWindowTitle("Convocation")
        progression.setMinimumDuration(0)
        progression.setAutoClose(False)
        progression.setAutoReset(False)
        progression.setValue(0)
        progression.show()
        QApplication.processEvents()

        for index_eleve, eleve in enumerate(eleves):
            if progression.wasCanceled():
                progression.close()
                return
            pourcentage = int(
                index_eleve * 100 / max(1, len(eleves))
            )
            progression.setLabelText(
                "G\u00e9n\u00e9ration des convocations... "
                + str(pourcentage) + " %"
            )
            progression.setValue(index_eleve)
            QApplication.processEvents()
            if (
                index_eleve > 0
                and index_eleve % 5 == 0
            ):
                html += (
                    '<div style="page-break-before: always">'
                    "</div>"
                )

            parent_nom = (
                (eleve.get("parent_full_name") or "").strip()
                or "le parent de l'élève"
            )

            impayes = (
                self._mois_impayes_avant(
                    eleve
                )
            )

            ecolage = (
                self._ecolage_eleve(eleve)
            )

            montant_total = (
                len(impayes) * ecolage
            )


            mois_texte = ", ".join(
                impayes
            ) if impayes else "—"

            if not impayes:
                mention_mois = "pour le mois de"
            elif len(impayes) == 1:
                mention_mois = "pour le mois de"
                mois_texte = impayes[0]
            else:
                mention_mois = "pour les mois de"
                if len(impayes) == 2:
                    mois_texte = (
                        impayes[0] + " et " + impayes[1]
                    )
                else:
                    mois_texte = (
                        ", ".join(impayes[:-1])
                        + " et " + impayes[-1]
                    )

            html += f"""
            <div style="border: 2pt double #000000; padding: 12px; margin-bottom: 12px;">
            <table width="100%">
            <tr>
            <td width="25%">
                <img src="{logo_uri}" width="60">
            </td>
            <td align="center">
                <h2 style="text-decoration: underline; border: 2pt double #000000; padding: 6px;">Avis aux parents d'élèves</h2>
            </td>
            <td width="25%" align="right">
                <img src="{logo_arabe_uri}" width="60">
            </td>
            </tr>
            </table>

            <p style="margin-top:8px">
            A Monsieur/Madame <i>{parent_nom.upper()}</i>, sauf erreur, vous tes
            invités  régler l'écolage de
            l'élève
            <b>{eleve.get('prenom', '')}
            {eleve.get('nom', '')}</b>,
            de la classe de
            <b>{self.get_class_name(eleve)}</b>,
            {mention_mois}
            <b>{mois_texte}</b>,
            avant le <b>25 {mois_courant}
            {annee_courante}</b>,
            le montant de
            <b>{montant_total:,.0f} KMF</b>.
            </p>

            <p align="right" style="margin-top:8px; font-size:14pt; font-style:italic;">Merci de votre compréhension.</p>

            </div>
            <hr>
            """

        progression.setValue(len(eleves))
        progression.close()

        html += """
        </body>
        </html>
        """

        from PySide6.QtCore import QUrl

        document.setBaseUrl(
            QUrl.fromLocalFile(
                str(
                    Path(__file__).resolve().parent
                )
            )
        )

        document.setHtml(html)

        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QHBoxLayout,
            QTextBrowser, QPushButton,
        )
        from PySide6.QtPrintSupport import (
            QPrinter, QPrintDialog,
        )
        from PySide6.QtGui import QPageSize

        apercu = QDialog(self)
        apercu.setWindowTitle("Apercu des convocations")
        apercu.resize(900, 700)

        disposition = QVBoxLayout(apercu)

        visionneuse = QTextBrowser(apercu)
        visionneuse.setHtml(html)
        disposition.addWidget(visionneuse)

        boutons = QHBoxLayout()
        boutons.addStretch()

        bouton_imprimer = QPushButton("Imprimer", apercu)
        bouton_pdf = QPushButton("Exporter en PDF", apercu)
        bouton_fermer = QPushButton("Fermer", apercu)
        boutons.addWidget(bouton_imprimer)
        boutons.addWidget(bouton_pdf)
        boutons.addWidget(bouton_fermer)
        disposition.addLayout(boutons)

        def imprimer_convocations():
            printer = QPrinter(
                QPrinter.PrinterMode.HighResolution
            )
            printer.setPageSize(
                QPageSize(QPageSize.PageSizeId.A4)
            )
            dialogue = QPrintDialog(printer, apercu)
            if dialogue.exec() == QDialog.DialogCode.Accepted:
                document.print_(printer)

        def exporter_convocations_pdf():
            from datetime import date as _date
            from pathlib import Path as _Path
            from PySide6.QtWidgets import (
                QFileDialog, QMessageBox,
            )

            nom_defaut = (
                "convocations_non_regles_"
                + _date.today().isoformat()
                + ".pdf"
            )
            chemin, _filtre = QFileDialog.getSaveFileName(
                apercu,
                "Exporter les convocations en PDF",
                str(_Path.home() / nom_defaut),
                "Fichiers PDF (*.pdf)",
            )
            if not chemin:
                return
            if not chemin.lower().endswith(".pdf"):
                chemin += ".pdf"

            printer = QPrinter(
                QPrinter.PrinterMode.HighResolution
            )
            printer.setOutputFormat(
                QPrinter.OutputFormat.PdfFormat
            )
            printer.setOutputFileName(chemin)
            printer.setPageSize(
                QPageSize(QPageSize.PageSizeId.A4)
            )
            document.print_(printer)

            QMessageBox.information(
                apercu,
                "Export PDF",
                "Convocations exportees :\n" + chemin,
            )

        bouton_imprimer.clicked.connect(
            imprimer_convocations
        )
        bouton_pdf.clicked.connect(
            exporter_convocations_pdf
        )
        bouton_fermer.clicked.connect(apercu.accept)

        apercu.exec()

    def on_tresorerie(self):
        """Fenêtre Trésorerie : recettes journalire,
        mensuelle et annuelle."""
        from datetime import date
        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QTableWidget,
            QTableWidgetItem, QHeaderView,
        )

        try:
            paiements = (
                self.settings_service
                if hasattr(self, "settings_service")
                else None
            )
        except Exception:
            paiements = None

        service = getattr(
            self, "student_service", None
        )
        try:
            from services.settings_service import (
                SettingsService,
            )
            service = SettingsService(self.api_client)
            paiements = service.get_student_payments()
        except Exception as error:
            paiements = []
            QMessageBox.critical(
                self, "Erreur", str(error)
            )

        if isinstance(paiements, dict):
            paiements = (
                paiements.get("items")
                or paiements.get("data")
                or paiements.get("results")
                or []
            )
        if not isinstance(paiements, list):
            paiements = []

        aujourdhui = date.today()
        mois_courant = aujourdhui.strftime("%Y-%m")
        journaliere = mensuelle = annuelle = 0.0

        groupes_journaliers = {}

        for paiement in paiements:
            if not isinstance(paiement, dict):
                continue
            try:
                montant = float(paiement.get("montant") or 0)
            except (TypeError, ValueError):
                montant = 0.0
            date_paiement = str(
                paiement.get("date_paiement")
                or paiement.get("date")
                or paiement.get("created_at")
                or ""
            )[:10]
            try:
                student_id = int(paiement.get("student_id") or 0)
            except (TypeError, ValueError):
                student_id = 0
            cle = (student_id, date_paiement)
            groupe = groupes_journaliers.setdefault(
                cle,
                {"montant": 0.0, "avance": 0.0, "remise": 0.0},
            )
            mode = str(paiement.get("mode_paiement") or "")
            if mode == "Avancement":
                groupe["avance"] += montant
            else:
                groupe["montant"] += montant
            try:
                remise = float(paiement.get("remise") or 0)
            except (TypeError, ValueError):
                remise = 0.0
            if remise > groupe["remise"]:
                groupe["remise"] = remise

        for (_student_id, date_paiement), groupe in (
            groupes_journaliers.items()
        ):
            montant_net = max(
                groupe["montant"]
                + groupe["avance"]
                - groupe["remise"],
                0,
            )
            annuelle += montant_net
            if date_paiement.startswith(mois_courant):
                mensuelle += montant_net
            if date_paiement == aujourdhui.isoformat():
                journaliere += montant_net

        dialogue = QDialog(self)
        dialogue.setWindowTitle(
            "Trésorerie - ENOUMECO"
        )
        dialogue.resize(520, 260)
        layout = QVBoxLayout(dialogue)

        table = QTableWidget(3, 2)
        table.setHorizontalHeaderLabels(
            ["Type de recette", "Montant (KMF)"]
        )
        donnees = [
            ("Recette Journalière",
             f"{journaliere:,.0f}".replace(",", " ")),
            ("Recette Mensuelle",
             f"{mensuelle:,.0f}".replace(",", " ")),
            ("Recette Annuelle",
             f"{annuelle:,.0f}".replace(",", " ")),
        ]
        for ligne, (type_recette, montant) in enumerate(donnees):
            table.setItem(
                ligne, 0, QTableWidgetItem(type_recette)
            )
            item = QTableWidgetItem(montant)
            item.setTextAlignment(
                Qt.AlignRight | Qt.AlignVCenter
            )
            table.setItem(ligne, 1, item)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        layout.addWidget(table)

        # ----- Date du jour -----
        date_du_jour = QLabel(
            "Date du jour : "
            + aujourdhui.strftime("%d/%m/%Y")
        )
        date_du_jour.setAlignment(Qt.AlignRight)
        date_du_jour.setStyleSheet(
            "font-weight: bold; color: #000000;"
        )
        layout.addWidget(date_du_jour)

        # ----- Boutons d'export et d'impression -----
        from PySide6.QtWidgets import QFileDialog
        from PySide6.QtGui import QTextDocument
        from PySide6.QtPrintSupport import (
            QPrinter, QPrintDialog,
        )

        def _html_tresorerie():
            lignes = "".join(
                f"<tr><td>{type_recette}</td>"
                f"<td style='text-align:right'>"
                f"{montant} KMF</td></tr>"
                for type_recette, montant in donnees
            )
            return (
                "<h2 style='color:#17365d;'>"
                "Trésorerie - ENOUMECO</h2>"
                "<p>Date du jour : "
                + aujourdhui.strftime("%d/%m/%Y")
                + "</p>"
                "<table border='1' cellspacing='0' "
                "cellpadding='6' width='100%'>"
                "<tr><th>Type de recette</th>"
                "<th>Montant (KMF)</th></tr>"
                + lignes + "</table>"
            )

        def exporter_excel():
            try:
                import csv
                chemin, _ = QFileDialog.getSaveFileName(
                    dialogue,
                    "Exporter en Excel",
                    "tresorerie.csv",
                    "CSV (*.csv)",
                )
                if not chemin:
                    return
                with open(
                    chemin, "w", newline="",
                    encoding="utf-8-sig",
                ) as f:
                    writer = csv.writer(f)
                    writer.writerow(
                        ["Type de recette",
                         "Montant (KMF)"]
                    )
                    for type_recette, montant in donnees:
                        writer.writerow(
                            [type_recette, montant]
                        )
                    writer.writerow(
                        ["Date du jour",
                         aujourdhui.strftime(
                             "%d/%m/%Y"
                         )]
                    )
                QMessageBox.information(
                    dialogue, "Succès",
                    "Export Excel (CSV) réussi.",
                )
            except Exception as error:
                QMessageBox.critical(
                    dialogue, "Erreur", str(error)
                )

        def exporter_pdf():
            try:
                chemin, _ = QFileDialog.getSaveFileName(
                    dialogue,
                    "Exporter en PDF",
                    "tresorerie.pdf",
                    "PDF (*.pdf)",
                )
                if not chemin:
                    return
                document = QTextDocument()
                document.setHtml(_html_tresorerie())
                imprimante = QPrinter(
                    QPrinter.HighResolution
                )
                imprimante.setOutputFormat(
                    QPrinter.PdfFormat
                )
                imprimante.setOutputFileName(chemin)
                document.print_(imprimante)
                QMessageBox.information(
                    dialogue, "Succès",
                    "Export PDF réussi.",
                )
            except Exception as error:
                QMessageBox.critical(
                    dialogue, "Erreur", str(error)
                )

        def imprimer():
            try:
                document = QTextDocument()
                document.setHtml(_html_tresorerie())
                imprimante = QPrinter()
                boite = QPrintDialog(
                    imprimante, dialogue
                )
                if boite.exec():
                    document.print_(imprimante)
            except Exception as error:
                QMessageBox.critical(
                    dialogue, "Erreur", str(error)
                )

        boutons = QHBoxLayout()
        boutons.addStretch()

        btn_imprimer = QPushButton("🖨️ Imprimer")
        btn_imprimer.clicked.connect(imprimer)
        boutons.addWidget(btn_imprimer)

        btn_excel = QPushButton("📊 Excel")
        btn_excel.clicked.connect(exporter_excel)
        boutons.addWidget(btn_excel)

        btn_pdf = QPushButton("📄 PDF")
        btn_pdf.clicked.connect(exporter_pdf)
        boutons.addWidget(btn_pdf)

        fermer = QPushButton("Fermer")
        fermer.clicked.connect(dialogue.accept)
        boutons.addWidget(fermer)

        layout.addLayout(boutons)

        dialogue.exec()

    def ouvrir_etat_paiements(self):
        """Ouvre l'état global des paiements depuis le module Scolarité."""
        from PySide6.QtWidgets import QMessageBox
        from services.settings_service import SettingsService

        api_client = getattr(self, "api_client", None)
        if api_client is None:
            api_client = getattr(self.parent(), "api_client", None)
        if api_client is None:
            QMessageBox.warning(
                self, "Erreur",
                "Client API introuvable pour charger les paiements.",
            )
            return

        settings_service = SettingsService(api_client)

        try:
            paiements = settings_service.get_student_payments()
        except Exception as exc:
            QMessageBox.warning(self, "Erreur", str(exc))
            return

        if isinstance(paiements, dict):
            paiements = paiements.get("results") or paiements.get("items") or []

        eleves = []
        page = 1
        while page <= 200:
            try:
                donnees = api_client.request(
                    "GET", "/api/students",
                    params={"page": page, "limit": 100},
                )
            except Exception:
                break
            if isinstance(donnees, dict):
                donnees = (donnees.get("results") or donnees.get("items")
                           or donnees.get("students") or [])
            if not isinstance(donnees, list) or not donnees:
                break
            eleves.extend(donnees)
            if len(donnees) < 100:
                break
            page += 1
        dialog = EtatPaiementsDialog(
            self, paiements, eleves, settings_service
        )
        dialog.exec()
    def on_paiement_selected(self):
        student = self.get_selected_student()
        if not student:
            QMessageBox.warning(
                self, "Sélection requise",
                "Veuillez sélectionner un élève.",
            )
            return
        form = PaymentForm(
            student=student,
            api_client=self.api_client,
            parent=self,
        )
        form.exec()
        self.load_students()

    def _nom_mois_precedent(
        self,
    ):
        """Retourne le nom du mois precedent
        (ex. Septembre 2026 si on est en octobre)."""

        from datetime import date

        aujourd_hui = date.today()

        if aujourd_hui.month == 1:
            mois_precedent = date(
                aujourd_hui.year - 1,
                12,
                1,
            )
        else:
            mois_num = aujourd_hui.month - 1
            # Mois scolaires uniquement : sauter Juillet (7) et Août (8)
            if mois_num in (7, 8):
                mois_num = 6
            mois_precedent = date(
                aujourd_hui.year,
                mois_num,
                1,
            )

        noms_mois = [
            "Janvier",
            "Février",
            "Mars",
            "Avril",
            "Mai",
            "Juin",
            "Juillet",
            "Août",
            "Septembre",
            "Octobre",
            "Novembre",
            "Décembre",
        ]

        return (
            f"{noms_mois[mois_precedent.month - 1]} "
            f"{mois_precedent.year}"
        )

    def _nom_mois_courant(self):
        from datetime import datetime
        mois_fr = [
            "Janvier", "Février", "Mars", "Avril",
            "Mai", "Juin", "Juillet", "Août",
            "Septembre", "Octobre", "Novembre", "Décembre",
        ]
        return mois_fr[datetime.now().month - 1]

    def _charger_paiements_mois_courant(self):
        from services.settings_service import SettingsService

        self.paiement_mois_courant = set()
        try:
            service = SettingsService(self.api_client)
            # Utiliser le mois affiché en haut de la fenêtre
            # (mme référence que le filtre État)
            mois_affiche = self._mois_affiche_reference()
            paiements = service.get_student_payments(
                mois=mois_affiche
            )
            if isinstance(paiements, dict):
                paiements = paiements.get(
                    "items", paiements.get("data", [])
                )
            for paiement in (
                paiements if isinstance(paiements, list) else []
            ):
                student_id = paiement.get("student_id")
                if student_id is not None:
                    self.paiement_mois_courant.add(student_id)
        except Exception:
            pass

    def ouvrir_bulletins_multiples(self):
        """Ouvre la boîte de dialogue de génération/export
        des bulletins pour plusieurs élèves."""
        from views.bulletins_multiples_dialog import (
            BulletinsMultiplesDialog,
        )

        eleves = (
            getattr(self, "_liste_eleves_affichee", None)
            or self.students
        )
        if not eleves:
            QMessageBox.information(
                self,
                "Information",
                "Aucun élève à afficher.",
            )
            return

        dialog = BulletinsMultiplesDialog(
            self.api_client,
            eleves,
            parent=self,
        )
        dialog.exec()

    def on_selection_changed(self):
        selected = (
            self.get_selected_student()
        )
        enabled = selected is not None


        self.btn_view.setEnabled(enabled)
        self.btn_edit.setEnabled(enabled)
        self.btn_delete.setEnabled(enabled)
        self.btn_bulletin.setEnabled(enabled)


    def _categorie_classe(
        self, nom_classe
    ):
        """Retourne la catégorie d'une classe
        ('Maternelle' ou 'Primaire') via
        category_id de la classe."""
        if not nom_classe:
            return ""
        try:
            # 1) Trouver la classe par son nom
            resp = self.api_client.request(
                "GET",
                "/api/classes",
                authenticated=True,
            )
            classes = (
                resp
                if isinstance(resp, list)
                else resp.get("items", [])
            )

            cible = nom_classe.strip().lower()
            category_id = None
            for c in classes:
                nom = str(
                    c.get("nom")
                    or c.get("classe")
                    or c.get("name")
                    or ""
                ).strip()
                if nom.lower() == cible:
                    category_id = c.get(
                        "category_id"
                    )
                    break

            if category_id is None:
                return ""

            # 2) Trouver le nom de la catégorie
            resp_cat = (
                self.api_client.request(
                    "GET",
                    "/api/class-categories",
                    authenticated=True,
                )
            )
            categories = (
                resp_cat
                if isinstance(resp_cat, list)
                else resp_cat.get(
                    "items", []
                )
            )
            for cat in categories:
                if cat.get("id") == (
                    category_id
                ):
                    return str(
                        cat.get("nom")
                        or cat.get("libelle")
                        or ""
                    )
        except Exception:
            pass
        return ""

    def creer_cr(self):
        """Ouvre l'aperçu du Certificat de Radiation."""
        student = self.get_selected_student()
        if not student:
            QMessageBox.warning(
                self,
                "Aucun élève sélectionné",
                "Veuillez sélectionner un élève "
                "dans le tableau.",
            )
            return

        from PySide6.QtWidgets import (
            QDialog,
            QVBoxLayout,
            QTextBrowser,
            QPushButton,
        )

        html = self._construire_html_cr(student)

        dialogue = QDialog(self)
        dialogue.setWindowTitle(
            "Certificat de Radiation - "
            f"{student.get('nom', '')} "
            f"{student.get('prenom', '')}"
        )
        dialogue.resize(1100, 750)

        layout = QVBoxLayout(dialogue)
        apercu = QTextBrowser()
        apercu.setHtml(html)
        layout.addWidget(apercu)

        btn_imprimer = QPushButton(
            "🖨 Imprimer"
        )
        btn_imprimer.clicked.connect(
            lambda: self._imprimer_cs(
                dialogue, html
            )
        )
        layout.addWidget(btn_imprimer)

        btn_pdf = QPushButton(
            "📄 Exporter en PDF"
        )
        btn_pdf.clicked.connect(
            lambda: self._exporter_cs_pdf(
                dialogue, html
            )
        )
        layout.addWidget(btn_pdf)

        dialogue.exec()

    def _construire_html_cr(
        self, student
    ):
        """Construit le HTML du Certificat
        de Radiation (A4 paysage)."""
        import datetime

        def formater_date_fr(valeur):
            valeur = str(valeur or "").strip()
            for fmt in (
                "%Y-%m-%d",
                "%Y/%m/%d",
                "%d/%m/%Y",
            ):
                try:
                    return (
                        datetime.datetime
                        .strptime(
                            valeur, fmt
                        )
                        .strftime("%d/%m/%Y")
                    )
                except ValueError:
                    continue
            return valeur

        def formater_annee(valeur):
            valeur = str(valeur or "").strip()
            if "/" in valeur:
                a, b = valeur.split("/", 1)
                if len(a) == 2 and len(b) == 2:
                    return (
                        f"20{a}/20{b}"
                    )
            return valeur

        nom = str(
            student.get("nom") or ""
        ).strip()
        prenom = str(
            student.get("prenom") or ""
        ).strip()
        nom_complet = f"{nom} {prenom}".strip()

        sexe = str(
            student.get("sexe") or ""
        ).strip().lower()
        est_fille = sexe.startswith("f")

        if est_fille:
            nee = "née"
        elif sexe.startswith("m"):
            nee = "né"
        else:
            nee = "né(e)"
        inscrite = (
            "inscrite" if est_fille else "inscrit"
        )
        il_elle = "elle" if est_fille else "il"

        date_naiss = formater_date_fr(
            student.get("date_naissance")
        )
        lieu_naiss = str(
            student.get("lieu_naissance") or ""
        )
        matricule = str(
            student.get("matricule") or ""
        )

        historique = (
            student.get("historique") or []
        )
        if not isinstance(historique, list):
            historique = []

        premiere_annee = ""
        premiere_classe = ""
        derniere_annee = ""
        derniere_classe = ""
        derniere_categorie = ""

        if historique:
            # Trier par année scolaire :
            # la plus ancienne en premier
            historique_trie = sorted(
                historique,
                key=lambda i: str(
                    i.get("annee") or ""
                ),
            )
            premier = historique_trie[0]
            dernier = historique_trie[-1]

            premiere_annee = formater_annee(
                premier.get("annee")
            )
            premiere_classe_seule = str(
                premier.get("classe") or ""
            )
            premiere_classe = (
                premiere_classe_seule
                + " "
                + formater_annee(premier.get("annee"))
            ).strip()
            derniere_annee = formater_annee(
                dernier.get("annee")
            )
            derniere_classe_seule = str(
                dernier.get("classe") or ""
            )
            derniere_classe = (
                derniere_classe_seule
                + " "
                + formater_annee(dernier.get("annee"))
            ).strip()

            # Catégorie de la classe de
            # l'ANCIENNE année scolaire
            # (ex. Moyenne section -> Maternelle)
            derniere_categorie = (
                self._categorie_classe(
                    premiere_classe_seule
                )
            )

        arret_cours = str(
            student.get("arret_cours") or ""
        ).strip().lower() in ("true", "1", "yes")

        dernier_mois = ""
        if arret_cours:
            annee_id = (
                student.get("school_year_id")
                or self.filter_year.currentData()
            )
            if hasattr(self, "_paiements_par_annee"):
                self._paiements_par_annee.pop(annee_id, None)
            mois_payes = self._mois_payes_eleve(student)
            if mois_payes:
                ordre = list(self.MOIS)
                payes_ordonnes = [
                    m for m in ordre
                    if self._normaliser_mois_texte(m)
                    in mois_payes
                ]
                if payes_ordonnes:
                    dernier_mois = payes_ordonnes[-1]

        if arret_cours and dernier_mois:
            texte_derniere_classe = (
                derniere_classe_seule
                + (
                    " le mois d'"
                    if dernier_mois.lower() == "octobre"
                    else " le mois de "
                )
                + dernier_mois.capitalize()
                + " "
                + derniere_annee.split("/")[0]
            )
        else:
            texte_derniere_classe = derniere_classe

        date_du_jour = (
            datetime.date.today().strftime(
                "%d/%m/%Y"
            )
        )

        return f"""
        <html>
        <body style="font-family:'Times New Roman', serif; margin:0; padding:0;">
            <table width="100%">
                <tr>
                    <td width="25%">
                        <img src="{_logo_uri_installe('logo_enoumeco_transparent.png')}" width="110" style="margin-top:0;">
                    </td>
                    <td width="50%"></td>
                    <td width="25%" align="right">
                        <img src="{_logo_uri_installe('logo_arabe_transparent.png')}" width="110" style="margin-top:0px;">
                    </td>
                </tr>
            </table>

            <p align="center" style="margin-top:2px; font-family:'Baskerville Old Face', serif;">
                <span style="font-size:36pt; font-weight:bold;">C</span>
                <span style="font-size:26pt; font-weight:bold;">ERTIFICAT DE </span>
                <span style="font-size:36pt; font-weight:bold;">R</span>
                <span style="font-size:26pt; font-weight:bold;">ADIATION</span>
            </p>

            <p style="font-size:12pt; text-align:justify; margin-top:8px; line-height:1.5;">
                Je soussigné, <b>Monsieur Mnamdji Ali</b>,
                Directeur de l'école communautaire
                <b><i>ENOUMECO</i></b>, certifie que l'élève
                <b>{nom_complet}</b>, {nee} le
                <b>{date_naiss}</b>  <b>{lieu_naiss}</b>,
                a suivi régulièrement ses cours en classe de
                <b>{premiere_classe}</b> jusqu'en classe de
                <b>{texte_derniere_classe}</b> sous le numéro
                matricule <b>{matricule}</b>.
                {il_elle.capitalize()} est {inscrite} sur nos
                registres depuis l'année scolaire
                {premiere_annee}.
                Pour la continuité des Études au
                {derniere_categorie}, l'élève
                <b>{nom_complet}</b> nous quitte sans
                aucun problème.
            </p>

            <p style="font-size:12pt; margin-top:8px;">
                En foi de quoi, ce présent certificat lui est
                délivré pour servir et valoir ce que de droit.
            </p>

            <table width="100%" style="margin-top:10px;">
                <tr>
                    <td width="58%"></td>
                    <td width="42%" align="center">
                        <p style="font-size:13pt;">
                            Fait  Moroni, le {date_du_jour}
                        </p>
                        <p style="font-size:18pt; margin-top:20px;">
                            <b>Le Directeur</b>
                        </p>
                        <p style="font-size:13pt; margin-top:25px;">
                            <b><i>Mnamdji ALI</i></b>
                        </p>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        """

    def creer_cs(self):
        """Ouvre l'aperçu du Certificat de Scolarité."""
        student = self.get_selected_student()
        if not student:
            QMessageBox.warning(
                self,
                "Aucun élève sélectionné",
                "Veuillez sélectionner un élève "
                "dans le tableau.",
            )
            return

        from PySide6.QtPrintSupport import (
            QPrinter,
            QPrintDialog,
        )
        from PySide6.QtGui import (
            QTextDocument,
            QPageLayout,
            QPageSize,
        )
        from PySide6.QtCore import QMarginsF
        from PySide6.QtWidgets import (
            QDialog,
            QVBoxLayout,
            QTextBrowser,
            QPushButton,
        )
        from PySide6.QtCore import Qt

        html = self._construire_html_cs(student)

        dialogue = QDialog(self)
        dialogue.setWindowTitle(
            "Certificat de Scolarité - "
            f"{student.get('nom', '')} "
            f"{student.get('prenom', '')}"
        )
        dialogue.resize(1100, 750)

        layout = QVBoxLayout(dialogue)
        apercu = QTextBrowser()
        apercu.setHtml(html)
        layout.addWidget(apercu)

        btn_imprimer = QPushButton(
            "🖨️ Imprimer"
        )
        btn_imprimer.clicked.connect(
            lambda: self._imprimer_cs(
                dialogue, html
            )
        )
        layout.addWidget(btn_imprimer)

        btn_pdf = QPushButton(
            "📄 Exporter en PDF"
        )
        btn_pdf.clicked.connect(
            lambda: self._exporter_cs_pdf(
                dialogue, html
            )
        )
        layout.addWidget(btn_pdf)

        dialogue.exec()

    def _imprimer_cs(self, parent, html):
        """Imprime le certificat en A4 paysage."""
        from PySide6.QtPrintSupport import (
            QPrinter,
            QPrintDialog,
        )
        from PySide6.QtGui import (
            QTextDocument,
            QPageLayout,
            QPageSize,
        )
        from PySide6.QtCore import QMarginsF
        from PySide6.QtWidgets import (
            QDialog,
            QMessageBox,
        )

        printer = QPrinter(
            QPrinter.HighResolution
        )
        printer.setPageSize(
            QPageSize(QPageSize.A4)
        )
        printer.setPageOrientation(
            QPageLayout.Landscape
        )
        printer.setPageMargins(
            QMarginsF(10, 10, 10, 10),
            QPageLayout.Millimeter,
        )

        dialog = QPrintDialog(printer, parent)
        if dialog.exec() != QDialog.Accepted:
            return

        printer.setPageOrientation(
            QPageLayout.Landscape
        )
        document = QTextDocument()
        document.setHtml(html)
        document.print_(printer)

    def _exporter_cs_pdf(
        self, parent, html
    ):
        """Exporte le certificat en PDF paysage."""
        from PySide6.QtPrintSupport import (
            QPrinter,
        )
        from PySide6.QtGui import (
            QTextDocument,
            QPageLayout,
            QPageSize,
        )
        from PySide6.QtCore import QMarginsF
        from PySide6.QtWidgets import (
            QFileDialog,
            QMessageBox,
        )

        chemin, _ = QFileDialog.getSaveFileName(
            parent,
            "Exporter le certificat en PDF",
            "",
            "PDF (*.pdf)",
        )
        if not chemin:
            return
        if not chemin.lower().endswith(".pdf"):
            chemin += ".pdf"

        printer = QPrinter(
            QPrinter.HighResolution
        )
        printer.setOutputFormat(
            QPrinter.PdfFormat
        )
        printer.setOutputFileName(chemin)
        printer.setPageSize(
            QPageSize(QPageSize.A4)
        )
        printer.setPageOrientation(
            QPageLayout.Landscape
        )
        printer.setPageMargins(
            QMarginsF(10, 10, 10, 10),
            QPageLayout.Millimeter,
        )

        document = QTextDocument()
        document.setHtml(html)
        document.print_(printer)

        QMessageBox.information(
            parent,
            "Exportation",
            f"Certificat exporté :\n{chemin}",
        )

    def _construire_html_cs(
        self, student
    ):
        """Construit le HTML du Certificat
        de Scolarité (A4 paysage)."""
        import datetime

        def formater_date_fr(valeur):
            valeur = str(valeur or "").strip()
            for fmt in (
                "%Y-%m-%d",
                "%Y/%m/%d",
                "%d/%m/%Y",
            ):
                try:
                    return (
                        datetime.datetime
                        .strptime(
                            valeur, fmt
                        )
                        .strftime("%d/%m/%Y")
                    )
                except ValueError:
                    continue
            return valeur

        def formater_annee(valeur):
            valeur = str(valeur or "").strip()
            if "/" in valeur:
                a, b = valeur.split("/", 1)
                if len(a) == 2 and len(b) == 2:
                    return (
                        f"20{a}/20{b}"
                    )
            return valeur

        nom = str(
            student.get("nom") or ""
        ).strip()
        prenom = str(
            student.get("prenom") or ""
        ).strip()
        nom_complet = f"{nom} {prenom}".strip()

        sexe = str(
            student.get("sexe") or ""
        ).strip().lower()
        est_fille = sexe.startswith("f")

        if est_fille:
            nee = "née"
        elif sexe.startswith("m"):
            nee = "né"
        else:
            nee = "né(e)"
        inscrite = (
            "inscrite" if est_fille else "inscrit"
        )
        il_elle = "elle" if est_fille else "il"
        e_f = "e" if est_fille else ""

        date_naiss = formater_date_fr(
            student.get("date_naissance")
        )
        lieu_naiss = str(
            student.get("lieu_naissance") or ""
        )
        matricule = str(
            student.get("matricule") or ""
        )

        historique = (
            student.get("historique") or []
        )
        if not isinstance(historique, list):
            historique = []

        annee_rentree = ""
        if historique:
            annee_rentree = formater_annee(
                historique[0].get("annee")
            )

        lignes_tableau = ""
        for item in historique:
            annee = formater_annee(
                item.get("annee")
            )
            classe = str(
                item.get("classe") or ""
            )
            lignes_tableau += (
                "<tr>"
                f'<td align="center">{annee}</td>'
                f'<td align="center">{classe}</td>'
                "<td></td>"
                "</tr>"
            )

        if not lignes_tableau:
            lignes_tableau = (
                '<tr><td colspan="3" align="center">'
                "Aucune scolarité enregistrée"
                "</td></tr>"
            )

        date_du_jour = (
            datetime.date.today().strftime(
                "%d/%m/%Y"
            )
        )

        return f"""
        <html>
        <body style="font-family:'Times New Roman', serif;">
            <table width="100%">
                <tr>
                    <td width="25%">
                        <img src="{_logo_uri_installe('logo_enoumeco_transparent.png')}" width="110" style="margin-top:0px;">
                    </td>
                    <td width="50%"></td>
                    <td width="25%" align="right">
                        <img src="{_logo_uri_installe('logo_arabe_transparent.png')}" width="110" style="margin-top:0px;">
                    </td>
                </tr>
            </table>

            <p align="center" style="margin-top:0px; font-family:'Baskerville Old Face', serif;">
                <span style="font-size:36pt; font-weight:bold;">C</span>
                <span style="font-size:26pt; font-weight:bold;">ERTIFICAT DE </span>
                <span style="font-size:36pt; font-weight:bold;">S</span>
                <span style="font-size:26pt; font-weight:bold;">COLARITE</span>
            </p>

            <p style="font-size:12pt; text-align:justify; margin-top:6px; line-height:1.4;">
                Je soussigné, <b>Monsieur Mnamdji Ali</b>,
                Directeur de l'école communautaire
                <b>ENOUMECO</b>, certifie que l'élève
                <b>{nom_complet}</b>, {nee} le {date_naiss}
                 {lieu_naiss}, est {inscrite} dans mon
                établissement depuis la rentrée scolaire
                {annee_rentree}.
            </p>

            <p align="center" style="font-size:15pt; margin-top:6px; margin-bottom:2px;">
                <b><u>Scolarités suivies :</u></b>
            </p>

            <table width="100%" cellpadding="6"
                   style="border-collapse:collapse; font-size:12pt;"
                   border="1">
                <tr style="background-color:#e8e8e8;">
                    <th>ANNÉES SCOLAIRES</th>
                    <th>CLASSES</th>
                    <th>OBSERVATIONS</th>
                </tr>
                {lignes_tableau}
            </table>

            <p style="font-size:12pt; margin-top:6px; line-height:1.4;">
                {il_elle.capitalize()} est enregistré{e_f}
                sous le numéro matricule <b>{matricule}</b>.
            </p>

            <p style="font-size:12pt; margin-top:6px;">
                En foi de quoi, ce présent certificat lui est
                délivré pour servir et valoir ce que de droit.
            </p>

            <table width="100%" style="margin-top:8px;">
                <tr>
                    <td width="58%"></td>
                    <td width="42%" align="center">
                        <p style="font-size:13pt;">
                            Fait  Moroni, le {date_du_jour}
                        </p>
                        <p style="font-size:16pt; margin-top:15px;">
                            <b>Le Directeur</b>
                        </p>
                        <p style="font-size:13pt; margin-top:25px;">
                            <b><i>Mnamdji ALI</i></b>
                        </p>
                    </td>
                </tr>
            </table>
        </body>
        </html>
        """

    def get_selected_student(
        self,
    ) -> Optional[Dict[str, Any]]:
        row = self.table.currentRow()


        if row < 0:
            return None


        item = self.table.item(
              row,
              2,
        )


        if item is None:
            return None


        selected_id = item.data(
            Qt.UserRole
        )


        for student in self.students:
            if str(student.get("id")) == str(
                selected_id
            ):
                return student


        return None


    def get_student_from_row(
        self,
        row: int,
    ) -> Optional[Dict[str, Any]]:
        if row < 0:
            return None
        item = self.table.item(row, 2)
        if item is None:
            return None
        student_id = item.data(Qt.UserRole)
        for student in self.students:
            if str(student.get("id")) == str(student_id):
                return student
        return None



        selected_id = item.data(
            Qt.UserRole
        )


        for student in self.students:
            if str(student.get("id")) == str(
                selected_id
            ):
                return student


        return None


    # ========================================================
    # EXPORT
    # ========================================================


    def on_export_excel(self):
        # Récupérer les élèves filtrés
        filtered_students = self.get_filtered_students()


        if not filtered_students:
            QMessageBox.warning(
                self,
                "Aucune donnée",
                "Aucun élève à exporter.",
            )
            return


        self.export_excel_requested.emit(filtered_students)


    def on_export_pdf(self):
        # Récupérer les élèves filtrés
        filtered_students = self.get_filtered_students()


        if not filtered_students:
            QMessageBox.warning(
                self,
                "Aucune donnée",
                "Aucun élève à exporter.",
            )
            return


        self.export_pdf_requested.emit(filtered_students)


    def get_filtered_students(self) -> List[Dict[str, Any]]:
        """Retourne la liste des élèves actuellement affichés (filtrés)."""
        filtered = []


        for row in range(self.table.rowCount()):
            item = self.table.item(row, 2)  # Colonne Matricule


            if item is None:
                continue


            student_id = item.data(Qt.UserRole)


            for student in self.students:
                if str(student.get("id")) == str(student_id):
                    filtered.append(student)
                    break


        return filtered


    # ========================================================
    # ACTIONS
    # ========================================================


    def view_selected_student(self):
        student = (
            self.get_selected_student()
        )


        if not student:
            return


        dialog = StudentCardDialog(
            student,
            self.api_client,
            self,
        )
        dialog.exec()


    def delete_selected_student(self):
        """Supprime tous les élèves sélectionnés aprs confirmation."""
        selection_model = self.table.selectionModel()

        if not selection_model:
            return

        lignes = sorted(
            {index.row() for index in selection_model.selectedRows()}
        )

        if not lignes:
            QMessageBox.warning(
                self,
                "Aucune sélection",
                "Veuillez sélectionner au moins un élève.",
            )
            return

        matricules = set()
        for ligne in lignes:
            item = self.table.item(ligne, 2)
            if item is not None:
                matricules.add(item.text().strip())

        eleves = [
            eleve
            for eleve in self.students
            if str(eleve.get("matricule", "")).strip()
            in matricules
        ]

        if not eleves:
            QMessageBox.warning(
                self,
                "Erreur",
                "Impossible d'identifier les élèves sélectionnés.",
            )
            return

        reponse = QMessageBox.question(
            self,
            "Confirmer la suppression",
            "Voulez-vous vraiment supprimer les "
            + str(len(eleves))
            + " élève(s) sélectionné(s) ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reponse != QMessageBox.Yes:
            return

        succes = 0
        echecs = []

        for eleve in eleves:
            try:
                self.student_service.delete_student(
                    eleve["id"]
                )
                succes += 1
            except Exception as exc:
                echecs.append(
                    str(eleve.get("prenom", ""))
                    + " "
                    + str(eleve.get("nom", ""))
                    + " : "
                    + str(exc)
                )

        if echecs:
            resume = (
                str(succes)
                + " élève(s) supprimé(s). "
                + str(len(echecs))
                + " Échec(s)."
            )
            QMessageBox.warning(
                self,
                "Suppression partielle",
                resume,
            )
        else:
            QMessageBox.information(
                self,
                "Succès",
                str(succes) + " élève(s) supprimé(s).",
            )

        self.load_students()


    def edit_selected_student(self):
        student = (
            self.get_selected_student()
        )


        if student:
            self.edit_student_requested.emit(
                student
            )


    def evaluations_selected_student(self):
        student = (
            self.get_selected_student()
        )


        if student:
            self.evaluations_requested.emit(
                student
            )


    def gerer_bulletin_eleve(self):
        """Ouvre le module bulletin pour l'élève sélectionné."""
        
        student = self.get_selected_student()
        
        if not student:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez sélectionner un élève dans le tableau."
            )
            return
        
        eleve_id = str(student.get("id", ""))
        nom = student.get("nom", "")
        prenom = student.get("prenom", "")
        
        # Émettre le signal pour ouvrir le bulletin
        self.open_bulletin_module.emit(eleve_id, nom, prenom)


    def gerer_notes_par_palier_eleve(self):  # ? NOUVELLE MÉTHODE
        """Ouvre le module bulletin avec l'onglet Notes par Palier pour l'élève sélectionné."""
        
        student = self.get_selected_student()
        
        if not student:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez sélectionner un élève dans le tableau."
            )
            return
        
        eleve_id = str(student.get("id", ""))
        nom = student.get("nom", "")
        prenom = student.get("prenom", "")
        
        # Émettre le signal pour ouvrir les notes par palier
        self.open_notes_bimestre_module.emit(eleve_id, nom, prenom)


    def on_double_click(
        self,
        row: int,
        column: int,
    ):
        student = self.get_student_from_row(
            row
        )


        if not student:
            return


        dialog = StudentCardDialog(
            student,
            self.api_client,
            self,
        )
        dialog.exec()


    # ========================================================
    # FERMETURE
    # ========================================================


    def closeEvent(self, event):
        if (
            self.load_thread is not None
            and self.load_thread.isRunning()
        ):
            self.load_thread.requestInterruption()
            self.load_thread.wait(2000)


        event.accept()













def _logo_uri_installe(nom):
    import sys
    base = Path(
        getattr(
            sys,
            "_MEIPASS",
            Path(__file__).resolve().parent.parent,
        )
    )
    chemin = base / "assets" / "images" / nom
    return chemin.as_uri() if chemin.is_file() else ""
