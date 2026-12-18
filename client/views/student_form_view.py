from pathlib import Path
import os

from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QSpinBox,
    QStyle,
    QStyleOptionButton,
    QStyleOptionViewItem,
    QStyledItemDelegate,
    QScrollArea,
    QWidget,
    QLabel,
    QLineEdit,
    QComboBox,
    QDateEdit,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QFileDialog,
    QMessageBox,
    QTableWidget,
    QTableWidgetItem,
)

from PySide6.QtCore import (
    Qt,
    Signal,
    QThread,
    QDate,
)

from PySide6.QtGui import (
    QStandardItemModel,
    QStandardItem,
    QPixmap,
    QFont,
)

from services.student_service import StudentService


# ============================================================
# THREAD CHARGEMENT CLASSES / ANNÉES SCOLAIRES
# ============================================================


class LoadSchoolDataThread(QThread):

    finished = Signal(object, object)
    error = Signal(str)

    def __init__(self, api_client):

        super().__init__()

        self.api_client = api_client

    def run(self):

        try:

            if not self.api_client.token:
                raise Exception(
                    "Utilisateur non connecté."
                )

            headers = {
                "Authorization": (
                    f"Bearer {self.api_client.token}"
                )
            }

            classes_response = (
                self.api_client.client.get(
                    "/api/classes",
                    headers=headers
                )
            )

            if classes_response.status_code != 200:
                raise Exception(
                    "Impossible de récupérer les classes.\n"
                    f"Erreur serveur : "
                    f"{classes_response.status_code}"
                )

            classes = classes_response.json()

            years_response = (
                self.api_client.client.get(
                    "/api/school-years/all",
                    headers=headers
                )
            )

            if years_response.status_code != 200:
                raise Exception(
                    "Impossible de récupérer les années scolaires.\n"
                    f"Erreur serveur : "
                    f"{years_response.status_code}"
                )

            school_years = years_response.json()

            self.finished.emit(
                classes,
                school_years
            )

        except Exception as e:

            self.error.emit(
                str(e)
            )


# ============================================================
# THREAD ENREGISTREMENT
# ============================================================


class SaveStudentThread(QThread):

    finished = Signal(object)
    error = Signal(str)

    def __init__(
        self,
        student_service,
        student_data,
        student_id=None,
        photo_path=None,
        remove_photo=False
    ):

        super().__init__()

        self.student_service = student_service
        self.student_data = student_data
        self.student_id = student_id
        self.photo_path = photo_path
        self.remove_photo = remove_photo

    def run(self):

        try:

            if self.student_id is None:
                result = (
                    self.student_service.create_student(
                        self.student_data,
                        self.photo_path
                    )
                )
            else:
                result = (
                    self.student_service.update_student(
                        self.student_id,
                        self.student_data,
                        self.photo_path,
                        self.remove_photo
                    )
                )

            self.finished.emit(result)

        except Exception as e:

            self.error.emit(str(e))


# ============================================================
# FORMULAIRE ÉLÈVE
# ============================================================




class StudentFormView(QWidget):

    back_requested = Signal()
    student_created = Signal()
    student_updated = Signal()

    def __init__(
        self,
        api_client,
        student=None,
        parent=None
    ):

        super().__init__(parent)

        self.api_client = api_client

        self.student_service = StudentService(
            api_client
        )

        self.student = student

        self.selected_photo_path = None
        self.remove_photo_requested = False
        self.save_thread = None
        self.school_data_thread = None
        self.code_actif_selectionne = None
        self.student_id = None

        self.init_ui()

        self.load_school_data()

        if self.student:
            self.load_student(self.student)

    # ========================================================
    # INTERFACE
    # ========================================================

    def init_ui(self):

        self.setStyleSheet("""
    QWidget {
        background-color: #f4f6fa;
        color: #1f2937;
        font-family: 'Segoe UI';
    }

    QLabel {
        background-color: transparent;
    }

    QLabel#photo_preview {
        background-color: transparent;
        border: none;
    }

    QGroupBox {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        margin-top: 14px;
        padding: 18px 16px 14px 16px;
        font-weight: 600;
    }

    QGroupBox::title {
        subcontrol-origin: margin;
        left: 16px;
        padding: 0 10px;
        color: #17365d;
        background-color: #ffffff;
        font-size: 13px;
        letter-spacing: 0.3px;
    }

    QLineEdit,
    QComboBox,
    QDateEdit,
    QSpinBox {
        background-color: #ffffff;
        border: 1px solid #16a34a;
        border-radius: 8px;
        padding: 8px 10px;
        min-height: 22px;
        color: #1f2937;
    }

    QLineEdit:hover,
    QComboBox:hover,
    QDateEdit:hover {
        border: 1px solid #22c55e;
    }

    QLineEdit:focus,
    QComboBox:focus,
    QDateEdit:focus {
        border: 2px solid #15803d;
        background-color: #f0fdf4;
    }

    QComboBox::drop-down {
        border: none;
        width: 24px;
    }

    QComboBox QAbstractItemView {
        background-color: #ffffff;
        border: 1px solid #d7dee9;
        border-radius: 8px;
        selection-background-color: #2563eb;
        selection-color: #ffffff;
        outline: none;
    }

    QTableWidget {
        background-color: #ffffff;
        border: 2px solid #17365d;
        border-radius: 10px;
        gridline-color: #17365d;
        selection-background-color: #dbeafe;
        selection-color: #1f2937;
        alternate-background-color: #f8fafc;
    }

    QHeaderView::section {
        background-color: #17365d;
        color: #ffffff;
        padding: 8px;
        border: none;
        font-weight: 600;
    }

    QTableWidget::item {
        padding: 8px;
        border-bottom: 1px solid #17365d;
    }

    QPushButton {
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 600;
        border: none;
    }

    QPushButton#btnSave {
        background-color: #16a34a;
        color: #ffffff;
    }

    QPushButton#btnSave:hover {
        background-color: #15803d;
    }

    QPushButton#btnSave:pressed {
        background-color: #166534;
    }

    QPushButton#btnBack {
        background-color: #e5e7eb;
        color: #374151;
    }

    QPushButton#btnBack:hover {
        background-color: #d1d5db;
    }

    QPushButton#btnPhoto {
        background-color: #2563eb;
        color: #ffffff;
    }

    QPushButton#btnPhoto:hover {
        background-color: #1d4ed8;
    }

    QPushButton#btnRemovePhoto {
        background-color: #dc2626;
        color: #ffffff;
    }

    QPushButton#btnRemovePhoto:hover {
        background-color: #b91c1c;
    }

    QPushButton#btnSupprimerCode {
        background-color: #fee2e2;
        color: #b91c1c;
        padding: 4px 12px;
        border: 1px solid #fecaca;
    }

    QPushButton#btnSupprimerCode:hover {
        background-color: #fecaca;
    }

    QCheckBox {
        spacing: 8px;
    }

    QCheckBox::indicator {
        width: 18px;
        height: 18px;
        border: 1px solid #94a3b8;
        border-radius: 5px;
        background-color: #ffffff;
    }

    QCheckBox::indicator:checked {
        background-color: #2563eb;
        border-color: #2563eb;
    }

    QScrollBar:vertical {
        background: #eef2f7;
        width: 10px;
        border-radius: 5px;
    }

    QScrollBar::handle:vertical {
        background: #c3cbd8;
        border-radius: 5px;
        min-height: 30px;
    }

    QScrollBar::handle:vertical:hover {
        background: #94a3b8;
    }
""")

        # ----------------------------------------------------
        # TITRE
        # ----------------------------------------------------

        self.title_label = QLabel()

        self.title_label.setFont(
            QFont("Segoe UI", 22, QFont.Bold)
        )

        self.title_label.setStyleSheet(
            "color: #17365d;"
        )

        self.title_label.setText(
            "Modifier l'élève"
            if self.student
            else "Nouvel élève"
        )

        subtitle = QLabel("Gestion du dossier scolaire de l'élève :")

        subtitle.setStyleSheet(
            "color: #17365d; font-size: 13px;"
        )

        # ----------------------------------------------------
        # PHOTO
        # ----------------------------------------------------

        photo_group = QGroupBox(
            "Photo de l'élève"
        )

        photo_layout = QHBoxLayout()

        self.photo_preview = QLabel()

        self.photo_preview.setFixedSize(
            150,
            180
        )

        self.photo_preview.setAlignment(
            Qt.AlignCenter
        )

        self.photo_preview.setStyleSheet("""
            QLabel {
                background-color: #f1f5f9;
                border: 2px dashed #94a3b8;
                border-radius: 8px;
                color: #17365d;
            }
        """)

        self.photo_preview.setText(
            "Aucune photo"
        )

        photo_buttons = QVBoxLayout()

        self.btn_import_photo = QPushButton(
            "📷  Importer une photo"
        )

        self.btn_import_photo.setObjectName(
            "btnPhoto"
        )

        self.btn_import_photo.clicked.connect(
            self.select_photo
        )

        self.btn_remove_photo = QPushButton(
            "🗑  Retirer la photo"
        )

        self.btn_remove_photo.setObjectName(
            "btnRemovePhoto"
        )

        self.btn_remove_photo.clicked.connect(
            self.remove_photo
        )

        photo_info = QLabel(
            "Formats acceptés : JPG, JPEG, PNG\n"
            "Taille maximale : 5 Mo\n\n"
            "La photo sera associée au dossier\n"
            "de l'élève."
        )

        photo_info.setStyleSheet(
            "color: #17365d;"
        )

        photo_buttons.addWidget(
            self.btn_import_photo
        )

        photo_buttons.addWidget(
            self.btn_remove_photo
        )

        self.btn_arret_cours = QPushButton(
            "\u23f8  Arr\u00eat des cours"
        )
        self.btn_arret_cours.setCheckable(True)
        self.btn_arret_cours.setChecked(False)
        self.btn_arret_cours.setStyleSheet(
            "QPushButton{padding:6px;border-radius:4px;}"
            "QPushButton:checked{background:#dc2626;color:white;}"
            "QPushButton:!checked{background:#e5e7eb;color:#374151;}"
        )
        photo_buttons.addWidget(
            self.btn_arret_cours
        )


        # ------------------------------------------------
        # LOGO ENOUMECO (grand format, centre)
        # ------------------------------------------------

        logo_photo = QLabel()

        chemin_logo = (
            Path(__file__).resolve()
            .parent.parent
            / "assets"
            / "images"
            / "logo Enoumeco.png"
        )

        if chemin_logo.exists():

            pixmap_logo = QPixmap(
                str(chemin_logo)
            )

            if not pixmap_logo.isNull():

                pixmap_logo = (
                    pixmap_logo.scaled(
                        175,
                        175,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )

                logo_photo.setPixmap(
                    pixmap_logo
                )

        logo_photo.setAlignment(
            Qt.AlignCenter
        )

        logo_photo.setFixedHeight(185)

        logo_photo.setStyleSheet(
            "background-color: transparent;"
        )

        photo_buttons.addSpacing(10)

        photo_buttons.addWidget(
            photo_info
        )

        photo_buttons.addStretch()

        photo_layout.addWidget(
            self.photo_preview
        )

        photo_layout.addLayout(
            photo_buttons
        )

        photo_layout.addStretch()

        photo_layout.addWidget(
            logo_photo
        )

        matricule_row = QHBoxLayout()
        matricule_label = QLabel("Matricule :")
        self.matricule_input = QLineEdit()
        self.matricule_input.setFixedWidth(160)
        self.matricule_input.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.matricule_input.setStyleSheet(
            "QLineEdit { color: #17365d; font-weight: bold;"
            " font-size: 18pt; }"
        )
        self.matricule_input.setVisible(False)
        matricule_row.addWidget(matricule_label)
        matricule_row.addWidget(self.matricule_input)
        photo_layout.addStretch()
        photo_layout.addLayout(matricule_row)

        # ------------------------------------------------
        # REMISE 50% (sous Matricule, a droite)
        # ------------------------------------------------
        remise_50_row = QHBoxLayout()
        remise_50_label = QLabel("Remise (50%) :")
        self.remise_50_input = QLineEdit()
        self.remise_50_input.setReadOnly(True)
        self.remise_50_input.setFixedWidth(160)
        self.remise_50_input.setAlignment(
            Qt.AlignmentFlag.AlignCenter
        )
        self.remise_50_input.setStyleSheet(
            "QLineEdit { color: #17365d; font-weight: bold;"
            " font-size: 18pt; }"
        )
        remise_50_row.addWidget(remise_50_label)
        remise_50_row.addWidget(self.remise_50_input)

        self.remise_50_toggle = QCheckBox("Figer la remise")
        self.remise_50_toggle.setChecked(True)

        photo_layout.addStretch()

        photo_layout.addLayout(remise_50_row)

        remise_50_check_row = QHBoxLayout()
        remise_50_check_row.addStretch()
        remise_50_check_row.addWidget(self.remise_50_toggle)
        photo_layout.addLayout(remise_50_check_row)

        photo_layout.addStretch()

        photo_group.setLayout(
            photo_layout
        )

        # ----------------------------------------------------
        # INFORMATIONS PERSONNELLES
        # ----------------------------------------------------

        personal_group = QGroupBox(
            "Informations personnelles"
        )

        personal_layout = QGridLayout()

        self.nom_input = QLineEdit()

        self.prenom_input = QLineEdit()

        self.date_naissance_input = QDateEdit()

        self.date_naissance_input.setCalendarPopup(
            True
        )

        self.date_naissance_input.setDisplayFormat(
            "dd/MM/yyyy"
        )

        self.date_naissance_input.setDate(
            QDate.currentDate()
        )

        self.lieu_naissance_input = QLineEdit()

        self.sexe_combo = QComboBox()

        self.sexe_combo.addItems([
            "",
            "Masculin",
            "Féminin",
        ])

        self.adresse_input = QLineEdit()

        personal_layout.addWidget(
            QLabel("Nom : *"),
            0, 0
        )

        personal_layout.addWidget(
            self.nom_input,
            0, 1
        )

        personal_layout.addWidget(
            QLabel("Prénom(s) : *"),
            0, 2
        )

        personal_layout.addWidget(
            self.prenom_input,
            0, 3
        )

        personal_layout.addWidget(
            QLabel("Date de naissance :"),
            1, 0
        )

        personal_layout.addWidget(
            self.date_naissance_input,
            1, 1
        )

        personal_layout.addWidget(
            QLabel("Lieu de naissance :"),
            1, 2
        )

        personal_layout.addWidget(
            self.lieu_naissance_input,
            1, 3
        )

        personal_layout.addWidget(
            QLabel("Sexe :"),
            2, 0
        )

        personal_layout.addWidget(
            self.sexe_combo,
            2, 1
        )

        personal_layout.addWidget(
            QLabel("Adresse :"),
            2, 2
        )

        personal_layout.addWidget(
            self.adresse_input,
            2, 3
        )

        personal_layout.setColumnStretch(
            1,
            1
        )

        personal_layout.setColumnStretch(
            3,
            1
        )

        personal_group.setLayout(
            personal_layout
        )

        # ----------------------------------------------------
        # RESPONSABLES
        # ----------------------------------------------------

        parents_group = QGroupBox(
            "Coordonnées des parents / responsables"
        )

        parents_layout = QGridLayout()

        self.parent_nom_input = QLineEdit()

        self.tel_a_input = QLineEdit()

        self.tel_b_input = QLineEdit()

        self.whatsapp_input = QLineEdit()

        parents_layout.addWidget(
            QLabel("Nom et Pr\u00e9nom du Parent :"),
            0, 0
        )

        parents_layout.addWidget(
            self.parent_nom_input,
            0, 1
        )

        parents_layout.addWidget(
            QLabel("T\u00e9l\u00e9phone parent A :"),
            1, 0
        )

        parents_layout.addWidget(
            self.tel_a_input,
            1, 1
        )

        parents_layout.addWidget(
            QLabel("T\u00e9l\u00e9phone parent B :"),
            2, 0
        )

        parents_layout.addWidget(
            self.tel_b_input,
            2, 1
        )

        parents_layout.addWidget(
            QLabel("WhatsApp parent :"),
            3, 0
        )

        parents_layout.addWidget(
            self.whatsapp_input,
            3, 1
        )

        parents_layout.setColumnStretch(
            1, 1
        )

        parents_group.setLayout(
            parents_layout
        )

        # ----------------------------------------------------
        # SCOLARITÉ
        # ----------------------------------------------------

        school_group = QGroupBox(
            "Informations scolaires"
        )

        school_layout = QGridLayout()

        self.etablissement_input = QLineEdit()

        # ====================================================
        # CLASSE
        # ====================================================

        self.classe_combo = QComboBox()

        self.classe_combo.addItem(
            "Chargement des classes...",
            None
        )

        # ====================================================
        # ANNÉE SCOLAIRE
        # ====================================================

        self.school_year_combo = QComboBox()

        self.school_year_combo.addItem(
            "Chargement des années scolaires...",
            None
        )

        school_layout.addWidget(
            QLabel("Établissement d'origine :"),
            0, 0
        )

        school_layout.addWidget(
            self.etablissement_input,
            0, 1, 1, 3
        )

        school_layout.addWidget(
            QLabel("Classe :"),
            1, 0
        )

        school_layout.addWidget(
            self.classe_combo,
            1, 1
        )

        school_layout.addWidget(
            QLabel("Année scolaire :"),
            1, 2
        )

        school_layout.addWidget(
            self.school_year_combo,
            1, 3
        )

        school_layout.setColumnStretch(
            1,
            1
        )

        school_layout.setColumnStretch(
            3,
            1
        )

        school_group.setLayout(
            school_layout
        )

        # --- Mode de paiement & Remise ---
        ligne_paiement = (
            school_layout.rowCount()
        )

        school_layout.addWidget(
            QLabel("Mode de paiement :"),
            ligne_paiement, 0
        )

        self.mode_paiement_combo = QComboBox()

        self.mode_paiement_combo.addItems([
            "Normal",
            "Boursier",
        ])

        school_layout.addWidget(
            self.mode_paiement_combo,
            ligne_paiement, 1, 1, 3
        )

        ligne_remise = (
            school_layout.rowCount()
        )

        school_layout.addWidget(
            QLabel("Garderie :"),
            ligne_remise, 0
        )

        self.remise_input = QSpinBox()

        self.remise_input.setRange(0, 100000)

        self.remise_input.setValue(1500)

        school_layout.addWidget(
            self.remise_input,
            ligne_remise, 1, 1, 2
        )

        self.garderie_toggle = QCheckBox("Garderie")
        self.garderie_toggle.setChecked(False)
        self.garderie_toggle.toggled.connect(
            self._on_garderie_toggle
        )
        school_layout.addWidget(
            self.garderie_toggle,
            ligne_remise, 3
        )

        ligne_ecolage = (
            school_layout.rowCount()
        )

        school_layout.addWidget(
            QLabel("Écolage Mensuel :"),
            ligne_ecolage, 0
        )

        self.ecolage_input = QLineEdit()

        self.ecolage_input.setReadOnly(True)

        school_layout.addWidget(
            self.ecolage_input,
            ligne_ecolage, 1, 1, 3
        )

        # Recalcul automatique
        self.classe_combo.currentIndexChanged.connect(
            self.mettre_a_jour_ecolage
        )

        self.mode_paiement_combo.currentTextChanged.connect(
            self.mettre_a_jour_ecolage
        )

        self.remise_input.valueChanged.connect(
            self.mettre_a_jour_ecolage
        )

        self.remise_50_toggle.toggled.connect(
            self.mettre_a_jour_ecolage
        )

        # + Coranique (montant fixe 3500 KMF)
        ligne_coranique = ligne_ecolage + 1
        school_layout.addWidget(
            QLabel("+ Coranique :"),
            ligne_coranique, 0
        )
        self.coranique_input = QLineEdit("3500 KMF")
        self.coranique_input.setReadOnly(True)
        school_layout.addWidget(
            self.coranique_input,
            ligne_coranique, 1, 1, 2
        )
        self.coranique_toggle = QCheckBox("+ Coranique")
        self.coranique_toggle.setChecked(False)
        self.coranique_toggle.toggled.connect(
            self._on_coranique_toggle
        )
        school_layout.addWidget(
            self.coranique_toggle,
            ligne_coranique, 3
        )

        # Écolage Mensuel final
        ligne_final = ligne_coranique + 1
        school_layout.addWidget(
            QLabel("Écolage Mensuel final :"),
            ligne_final, 0
        )
        self.ecolage_final_input = QLineEdit()
        self.ecolage_final_input.setReadOnly(True)
        school_layout.addWidget(
            self.ecolage_final_input,
            ligne_final, 1, 1, 3
        )

        self._ecolage_rules = None

        # ====================================================
        # HISTORIQUE DES CODES (tableau actif)
        # ====================================================

        historique_group = QGroupBox(
            "Historique des codes de l'élève"
        )

        historique_layout = QVBoxLayout()

        self.historique_table = QTableWidget()

        self.historique_table.setAlternatingRowColors(True)

        self.historique_table.verticalHeader().setDefaultSectionSize(48)
        self.historique_table.setFixedHeight(180)

        self.historique_table.setColumnCount(5)

        self.historique_table.setHorizontalHeaderLabels(
            ["Code", "Année scolaire", "Classe", "Statut", "Action"]
        )

        self.historique_table.setFixedHeight(280)

        self.historique_table.verticalHeader(
        ).setVisible(False)

        self.historique_table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )

        self.historique_table.setColumnWidth(
            0, 170
        )

        self.historique_table.setColumnWidth(
            1, 180
        )

        self.historique_table.setColumnWidth(
            2, 170
        )

        self.historique_table.setColumnWidth(
            3, 120
        )

        self.historique_table.setColumnWidth(
            4, 150
        )

        historique_layout.addWidget(
            self.historique_table
        )
        historique_group.setLayout(
            historique_layout
        )

        # ----------------------------------------------------
        # BOUTONS
        # ----------------------------------------------------

        buttons_layout = QHBoxLayout()

        self.btn_retour = QPushButton(
            "← Retour"
        )

        self.btn_retour.setObjectName(
            "btnBack"
        )

        self.btn_retour.clicked.connect(
            self.back_requested.emit
        )

        self.btn_save = QPushButton()

        self.btn_save.setObjectName(
            "btnSave"
        )

        self.btn_save.setText(
            "✓  Enregistrer les modifications"
            if self.student
            else "✓  Enregistrer l'élève"
        )

        self.btn_save.clicked.connect(
            self.on_save
        )

        buttons_layout.addWidget(
            self.btn_retour
        )

        buttons_layout.addStretch()

        buttons_layout.addWidget(
            self.btn_save
        )

        # ----------------------------------------------------
        # LAYOUT PRINCIPAL
        # ----------------------------------------------------

        main_layout = QVBoxLayout()

        main_layout.setContentsMargins(
            30, 25, 30, 25
        )

        main_layout.setSpacing(12)

        # ------------------------------------------------
        # LOGO + TITRE
        # ------------------------------------------------

        entete_layout = QHBoxLayout()

        entete_layout.setSpacing(14)

        logo_label = QLabel()

        chemin_logo = (
            Path(__file__).resolve()
            .parent.parent
            / "assets"
            / "images"
            / "logo Enoumeco.png"
        )

        if chemin_logo.exists():

            pixmap_logo = QPixmap(
                str(chemin_logo)
            )

            if not pixmap_logo.isNull():

                pixmap_logo = (
                    pixmap_logo.scaled(
                        48,
                        48,
                        Qt.KeepAspectRatio,
                        Qt.SmoothTransformation,
                    )
                )

                logo_label.setPixmap(
                    pixmap_logo
                )

        logo_label.setFixedSize(48, 48)

        logo_label.setStyleSheet(
            "background-color: transparent;"
        )

        entete_layout.addWidget(logo_label)

        texte_entete = QVBoxLayout()

        texte_entete.addWidget(
            self.title_label
        )

        texte_entete.addWidget(
            subtitle
        )

        entete_layout.addLayout(
            texte_entete
        )

        entete_layout.addStretch()

        main_layout.addLayout(
            entete_layout
        )

        main_layout.addSpacing(8)

        main_layout.addWidget(
            photo_group
        )

        main_layout.addWidget(
            personal_group
        )

        main_layout.addWidget(
            parents_group
        )

        main_layout.addWidget(
            school_group
        )

        main_layout.addWidget(
            historique_group
        )

        main_layout.addStretch()

        main_layout.addLayout(
            buttons_layout
        )

        conteneur = QWidget()
        conteneur.setLayout(main_layout)

        defilement = QScrollArea()
        defilement.setWidgetResizable(True)
        defilement.setWidget(conteneur)

        layout_externe = QVBoxLayout(self)
        layout_externe.setContentsMargins(0, 0, 0, 0)
        layout_externe.addWidget(defilement)

        self.setMinimumSize(1000, 750)

    # ========================================================
    # CHARGER CLASSES / ANNÉES SCOLAIRES
    # ========================================================

    def load_school_data(self):

        self.school_data_thread = (
            LoadSchoolDataThread(
                self.api_client
            )
        )

        self.school_data_thread.finished.connect(
            self.on_school_data_loaded
        )

        self.school_data_thread.error.connect(
            self.on_school_data_error
        )

        self.school_data_thread.start()

    # ========================================================
    # DONNÉES SCOLAIRES CHARGÉES
    # ========================================================

    def on_school_data_loaded(
        self,
        classes,
        school_years
    ):

        self.classe_combo.clear()

        self.classe_combo.addItem(
            "Sélectionner une classe",
            None
        )

        for class_item in classes:

            class_id = class_item.get(
                "id"
            )

            class_name = class_item.get(
                "nom",
                ""
            )

            if class_id is None:
                continue

            self.classe_combo.addItem(
                class_name,
                class_id
            )

        self.school_year_combo.clear()

        self.school_year_combo.addItem(
            "Sélectionner une année scolaire",
            None
        )

        for year_item in school_years:

            year_id = year_item.get(
                "id"
            )

            year_label = year_item.get(
                "libelle",
                ""
            )

            if year_id is None:
                continue

            self.school_year_combo.addItem(
                year_label,
                year_id
            )

        if self.student:

            self.select_combo_value(
                self.classe_combo,
                self.student.get(
                    "classe_id"
                )
            )

            self.select_combo_value(
                self.school_year_combo,
                self.student.get(
                    "school_year_id"
                )
            )

    # ========================================================
    # ERREUR CHARGEMENT DONNÉES SCOLAIRES
    # ========================================================

    def on_school_data_error(
        self,
        error_message
    ):

        self.classe_combo.clear()

        self.classe_combo.addItem(
            "Impossible de charger les classes",
            None
        )

        self.school_year_combo.clear()

        self.school_year_combo.addItem(
            "Impossible de charger les années",
            None
        )

        pass

        QMessageBox.warning(
            self,
            "Données scolaires",
            (
                "Les classes ou les années scolaires "
                "n'ont pas pu être chargées.\n\n"
                f"Détail : {error_message}"
            )
        )

    # ========================================================
    # SÉLECTIONNER UNE VALEUR DANS UNE COMBOBOX
    # ========================================================

    def select_combo_value(
        self,
        combo,
        value
    ):

        if value is None:
            return

        try:

            value = int(value)

        except (
            TypeError,
            ValueError
        ):

            return

        index = combo.findData(
            value
        )

        if index >= 0:

            combo.setCurrentIndex(
                index
            )

    # ========================================================
    # CHOISIR PHOTO
    # ========================================================

    def select_photo(self):

        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Sélectionner la photo de l'élève",
            "",
            "Images (*.jpg *.jpeg *.png)"
        )

        if not file_path:
            return

        if not os.path.exists(file_path):
            return

        file_size = os.path.getsize(
            file_path
        )

        if file_size > 5 * 1024 * 1024:

            QMessageBox.warning(
                self,
                "Photo trop volumineuse",
                "La photo ne doit pas dépasser 5 Mo."
            )

            return

        self.selected_photo_path = file_path

        self.remove_photo_requested = False

        pixmap = QPixmap(file_path)

        if pixmap.isNull():

            QMessageBox.warning(
                self,
                "Photo invalide",
                "Impossible de charger cette image."
            )

            self.selected_photo_path = None

            return

        self.display_photo(
            pixmap
        )

    # ========================================================
    # AFFICHER PHOTO
    # ========================================================

    def display_photo(
        self,
        pixmap
    ):

        scaled = pixmap.scaled(
            self.photo_preview.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )

        self.photo_preview.setPixmap(
            scaled
        )

        self.photo_preview.setText("")

    # ========================================================
    # RETIRER PHOTO
    # ========================================================

    def remove_photo(self):

        self.selected_photo_path = None

        if self.student:
            self.remove_photo_requested = True

        self.photo_preview.clear()

        self.photo_preview.setText(
            "Aucune photo"
        )

    # ========================================================
    # CHARGER ÉLÈVE
    # ========================================================

    def load_student(
        self,
        student
    ):

        self.student_id = student.get(
            "id"
        )

        arret = str(
            student.get("arret_cours") or ""
        ).strip().lower()
        self.btn_arret_cours.setChecked(
            arret in ("true", "1", "yes")
        )

        self.nom_input.setText(
            student.get("nom", "")
        )

        self.prenom_input.setText(
            student.get("prenom", "")
        )

        self.lieu_naissance_input.setText(
            student.get(
                "lieu_naissance",
                ""
            ) or ""
        )

        self.adresse_input.setText(
            student.get(
                "adresse",
                ""
            ) or ""
        )

        self.parent_nom_input.setText(
            student.get(
                "parent_full_name",
                ""
            ) or ""
        )

        self.tel_a_input.setText(
            student.get(
                "telephone_parent_a",
                ""
            ) or ""
        )

        self.tel_b_input.setText(
            student.get(
                "telephone_parent_b",
                ""
            ) or ""
        )

        self.whatsapp_input.setText(
            student.get(
                "whatsapp_parent",
                ""
            ) or ""
        )

        self.etablissement_input.setText(
            student.get(
                "etablissement_origine",
                ""
            ) or ""
        )

        mode_paiement = student.get(
            "mode_paiement"
        ) or "Normal"

        index_mode = (
            self.mode_paiement_combo.findText(
                mode_paiement
            )
        )

        if index_mode >= 0:

            self.mode_paiement_combo.setCurrentIndex(
                index_mode
            )

        self.remise_input.setValue(
            student.get("garderie") or 1500
        )
        if "garderie_inclus" in student:
            self.garderie_toggle.setChecked(
                str(student.get("garderie_inclus", "")).lower()
                in ("true", "1", "yes")
            )
        matricule = str(student.get("matricule") or "")
        self.matricule_input.setText(matricule)
        self.matricule_input.setVisible(bool(matricule))

        remise_50 = str(
            student.get("remise_50") or ""
        ).strip().lower()
        self.remise_50_toggle.setChecked(
            remise_50 in ("true", "1", "yes")
        )

        self.mettre_a_jour_ecolage()
        self.coranique_toggle.setChecked(
            str(student.get("coranique_inclus", "")).lower()
            in ("true", "1", "yes")
        )
        self._mettre_a_jour_ecolage_final()

        self.pending_classe_id = student.get(
            "classe_id"
        )

        self.pending_school_year_id = student.get(
            "school_year_id"
        )

        sexe = student.get(
            "sexe",
            ""
        ) or ""

        index = self.sexe_combo.findText(
            sexe
        )

        if index >= 0:

            self.sexe_combo.setCurrentIndex(
                index
            )

        date_naissance = student.get(
            "date_naissance"
        )

        if date_naissance:

            qdate = QDate.fromString(
                str(date_naissance),
                "yyyy-MM-dd"
            )

            if qdate.isValid():

                self.date_naissance_input.setDate(
                    qdate
                )

        photo = student.get(
            "photo"
        )

        if photo:

            self.load_remote_photo(
                photo
            )

        # ----------------------------------------------------
        # HISTORIQUE DES CODES (tableau actif)
        # ----------------------------------------------------

        historique = student.get(
            "historique"
        ) or []

        # --- Tableau Historique ---

        table = self.historique_table

        table.setRowCount(0)

        table.setRowCount(
            len(historique)
        )

        for rang, item in enumerate(
            historique
        ):

            # --- Code + case à cocher (à droite) ---
            est_actif = (
                student.get("code_actif_id")
                == item.get("id")
            )

            case_code = QCheckBox()

            case_code.setChecked(est_actif)

            case_code.toggled.connect(
                lambda coche, iid=item.get("id"),
                r=rang:
                self.on_code_case_change(
                    coche, iid, r
                )
            )

            widget_code = QWidget()

            layout_code = QHBoxLayout(
                widget_code
            )

            layout_code.setContentsMargins(
                4, 0, 4, 0
            )

            layout_code.addWidget(
                QLabel(
                    str(
                        item.get("code") or ""
                    )
                )
            )

            layout_code.addStretch()

            layout_code.addWidget(case_code)

            layout_code.setAlignment(
                Qt.AlignCenter
            )

            table.setCellWidget(
                rang, 0,
                widget_code,
            )

            item_annee = QTableWidgetItem(
                str(
                    item.get("annee") or ""
                )
            )

            item_annee.setTextAlignment(
                Qt.AlignCenter
            )

            table.setItem(
                rang, 1,
                item_annee,
            )

            item_classe = QTableWidgetItem(
                str(
                    item.get("classe") or ""
                )
            )

            item_classe.setTextAlignment(
                Qt.AlignCenter
            )

            table.setItem(
                rang, 2,
                item_classe,
            )

            est_actif = (
                student.get("code_actif_id")
                == item.get("id")
            )

            cellule_statut = QTableWidgetItem(
                "✔ Actif"
                if est_actif
                else "— Inactif"
            )

            if est_actif:

                cellule_statut.setForeground(
                    Qt.green
                )

            else:

                cellule_statut.setForeground(
                    Qt.gray
                )

            table.setItem(
                rang, 3,
                cellule_statut,
            )

            bouton = QPushButton(
                "\U0001F5D1"
            )

            bouton.setObjectName(
                "btnSupprimerCode"
            )

            bouton.setToolTip(
                "Supprimer ce code"
            )

            inscription_id = item.get(
                "id"
            )

            bouton.setProperty(
                "inscription_id",
                inscription_id,
            )

            def on_supprimer(
                _=False,
                iid=inscription_id,
            ):

                self.supprimer_code(iid)

            bouton.clicked.connect(
                on_supprimer
            )

            bouton.setCursor(
                Qt.PointingHandCursor
            )

            bouton.setFixedSize(36, 30)

            widget_action = QWidget()

            layout_action = QHBoxLayout(
                widget_action
            )

            layout_action.setContentsMargins(
                4, 2, 4, 2
            )

            layout_action.addWidget(bouton)

            table.setCellWidget(
                rang, 4,
                widget_action
            )

            table.setRowHeight(
                rang, 40
            )

    # ========================================================
    # PHOTO SERVEUR
    # ========================================================

    def load_remote_photo(
        self,
        photo_path
    ):

        try:

            response = (
                self.api_client.client.get(
                    photo_path
                )
            )

            if response.status_code != 200:
                return

            pixmap = QPixmap()

            if pixmap.loadFromData(
                response.content
            ):

                self.display_photo(
                    pixmap
                )

        except Exception as e:

            pass

    # ========================================================
    # SUPPRIMER UN CODE (HISTORIQUE)
    # ========================================================




    def _get_ecolage_rules(self):
        """Récupère (une fois) les règles d'écolage."""
        if self._ecolage_rules is None:
            try:
                reponse = self.api_client.request(
                    "GET",
                    "/api/ecolage/rules",
                )
                self._ecolage_rules = reponse or []
            except Exception as e:
                print(
                    "DEBUG ecolage rules ERREUR: "
                    f"{e}"
                )
                self._ecolage_rules = []
        return self._ecolage_rules

    def mettre_a_jour_ecolage(self):
        """Affiche l'écolage selon classe, mode
        et remise ; remise inactive si Boursier."""

        if not hasattr(
            self, "ecolage_input"
        ):
            return

        classe_id = (
            self.classe_combo.currentData()
        )

        mode = (
            self.mode_paiement_combo
            .currentText()
        )

        remise = self.remise_input.value()

        rules = self._get_ecolage_rules()

        montant = None

        # Règle exacte : classe + mode
        for r in rules:

            if (
                r.get("classe_id") == classe_id
                and r.get("mode_paiement")
                == mode
            ):
                montant = r.get("montant")
                break

        # Repli sur la règle Normal
        if montant is None:

            for r in rules:

                if (
                    r.get("classe_id")
                    == classe_id
                    and r.get("mode_paiement")
                    == "Normal"
                ):
                    montant = r.get("montant")
                    break

        if montant is None:

            self.ecolage_input.setText(
                "Tarif non défini"
            )

            self.remise_50_input.setText("")

            return

        montant_final = montant

        if (
            getattr(self, "remise_50_toggle", None)
            and self.remise_50_toggle.isChecked()
        ):
            montant_final = montant / 2

        self.ecolage_input.setText(
            f"{montant_final:,.0f}"
        )

        if (
            getattr(self, "remise_50_toggle", None)
            and self.remise_50_toggle.isChecked()
        ):
            self.remise_50_input.setText(
                f"{montant / 2:,.0f}"
            )
        else:
            self.remise_50_input.setText("0")
        self._mettre_a_jour_ecolage_final()

    def _on_garderie_toggle(self, coche):
        """Case cochée = Garderie activée et verrouillée."""
        self._mettre_a_jour_ecolage_final()

    def _on_coranique_toggle(self, coche):
        """Case cochée = + Coranique activé et verrouillé."""
        self._mettre_a_jour_ecolage_final(coche)

    def _montant_ecolage_initial(self):
        """Lit le montant initial de l'ecolage mensuel."""
        texte = (
            self.ecolage_input.text()
            .replace(",", "")
            .replace(" ", "")
            .strip()
        )
        try:
            return float(texte)
        except ValueError:
            return 0.0

    def _mettre_a_jour_ecolage_final(self, _=None):
        """Ecolage final = initial + garderie + coranique - remise."""
        if not hasattr(self, "ecolage_final_input"):
            return
        total = self._montant_ecolage_initial()
        if self.garderie_toggle.isChecked():
            total += self.remise_input.value()
        if self.coranique_toggle.isChecked():
            total += 3500
        total = max(total, 0)
        self.ecolage_final_input.setText(f"{total:,.0f}")

    def on_code_case_change(
        self,
        coche,
        inscription_id,
        rang,
    ):
        """Cochage exclusif + mise à jour du statut."""

        table = self.historique_table

        if coche:

            # Décocher les autres cases
            for r in range(table.rowCount()):

                widget = table.cellWidget(r, 0)

                if widget is None:
                    continue

                case = widget.findChild(QCheckBox)

                if case and r != rang:

                    case.blockSignals(True)

                    case.setChecked(False)

                    case.blockSignals(False)

            self.code_actif_selectionne = (
                inscription_id
            )

        else:

            # Décochage autorisé :
            # aucun code actif -> tous les groupes
            # s'affichent dans la liste des élèves.

            self.code_actif_selectionne = None

        # Mettre à jour la colonne Statut
        self.mettre_a_jour_statuts()

        # Enregistrer immédiatement
        # (inscription_id = None si tout décoché)
        self.envoyer_code_actif()

    def mettre_a_jour_statuts(self):
        """Synchronise la colonne Statut avec
        la case cochée."""

        table = self.historique_table

        for r in range(table.rowCount()):

            widget = table.cellWidget(r, 0)

            if widget is None:
                continue

            case = widget.findChild(QCheckBox)

            if case is None:
                continue

            actif = case.isChecked()

            cellule = table.item(r, 3)

            if cellule is None:
                continue

            cellule.setText(
                "✔ Actif"
                if actif
                else "— Inactif"
            )

            cellule.setForeground(
                Qt.green
                if actif
                else Qt.gray
            )

    def supprimer_code(
        self,
        inscription_id
    ):

        if not inscription_id:
            return

        reponse = QMessageBox.question(
            self,
            "Confirmation",
            "Supprimer ce code ?\n"
            "Cette action est définitive.",
        )

        if reponse != QMessageBox.Yes:
            return

        try:

            if not self.api_client.token:
                raise Exception(
                    "Utilisateur non connecté."
                )

            headers = {
                "Authorization": (
                    f"Bearer "
                    f"{self.api_client.token}"
                )
            }

            url = (
                f"/api/students/"
                f"{self.student_id}/"
                f"inscriptions/"
                f"{inscription_id}"
            )

            response = (
                self.api_client.client.delete(
                    url,
                    headers=headers
                )
            )

            if response.status_code != 200:

                QMessageBox.critical(
                    self,
                    "Erreur",
                    "Impossible de supprimer "
                    "le code.\n\n"
                    f"Détail : "
                    f"{response.status_code}"
                )

                return

            table = self.historique_table

            for rang in range(
                table.rowCount()
            ):

                bouton = (
                    table.cellWidget(
                        rang, 3
                    )
                )

                if bouton and (
                    bouton.property(
                        "inscription_id"
                    )
                    == inscription_id
                ):

                    table.removeRow(
                        rang
                    )

                    break

            QMessageBox.information(
                self,
                "Succès",
                "Code supprimé.",
            )

        except Exception as e:

            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de supprimer "
                "le code.\n\n"
                f"Détail : {e}"
            )

    # ========================================================
    # ENREGISTRER
    # ========================================================

    def on_save(self):
# [debug désactivé]         print("DEBUG on_save: student_id =", self.student.get("id") if self.student else None)
        nom = self.nom_input.text().strip()

        prenom = (
            self.prenom_input.text().strip()
        )

        if len(nom) < 2:

            QMessageBox.warning(
                self,
                "Information manquante",
                "Veuillez saisir le nom de l'élève."
            )

            self.nom_input.setFocus()

            return

        if len(prenom) < 2:

            QMessageBox.warning(
                self,
                "Information manquante",
                "Veuillez saisir le prénom de l'élève."
            )

            self.prenom_input.setFocus()

            return

        classe_id = self.classe_combo.currentData()

        school_year_id = (
            self.school_year_combo.currentData()
        )

        date_value = (
            self.date_naissance_input.date()
        )

        student_data = {

            "nom": nom.upper(),

            "prenom": prenom.title(),

            "date_naissance":
                date_value.toString(
                    "yyyy-MM-dd"
                ),

            "lieu_naissance":
                self.lieu_naissance_input
                .text()
                .strip(),

            "sexe":
                self.sexe_combo.currentText(),

            "adresse":
                self.adresse_input
                .text()
                .strip(),

            "parent_full_name":
                self.parent_nom_input
                .text()
                .strip(),

            "telephone_parent_a":
                self.tel_a_input
                .text()
                .strip(),

            "telephone_parent_b":
                self.tel_b_input
                .text()
                .strip(),

            "whatsapp_parent":
                self.whatsapp_input
                .text()
                .strip(),

            "etablissement_origine":
                self.etablissement_input
                .text()
                .strip(),

            "classe_id":
                classe_id,

            "school_year_id":
                school_year_id,

            "mode_paiement":
                self.mode_paiement_combo.currentText(),
            "arret_cours": (
                "true"
                if self.btn_arret_cours.isChecked()
                else "false"
            ),

            "coranique_inclus": (
                "true"
                if self.coranique_toggle.isChecked()
                else "false"
            ),

            "garderie":
                self.remise_input.value(),
            "garderie_inclus": (
                "true"
                if self.garderie_toggle.isChecked()
                else "false"
            ),
            "matricule": self.matricule_input.text().strip(),
            "remise_50": (
                "true"
                if self.remise_50_toggle.isChecked()
                else "false"
            ),
            "ecolage_final": (
                self.ecolage_final_input.text()
                .replace(",", "")
                .replace(" ", "")
                .strip() or "0"
            ),
            "remise_verrouillee": (
                "true"
                if self.remise_50_toggle.isChecked()
                else "false"
            ),
        }

        matricule_saisi = (
            self.matricule_input.text().strip()
        )

        if matricule_saisi:

            eleves_existants = (
                self.student_service.get_all_students(
                    search=matricule_saisi,
                    limit=100,
                )
            )

            for eleve in eleves_existants:

                matricule_existant = str(
                    eleve.get("matricule") or ""
                ).strip()

                if matricule_existant == matricule_saisi:

                    id_eleve = eleve.get("id")

                    id_courant = (
                        self.student.get("id")
                        if self.student
                        else None
                    )

                    if id_eleve != id_courant:

                        from PySide6.QtWidgets import QMessageBox

                        QMessageBox.warning(
                            self,
                            "Matricule existant",
                            "Matricule existe déjà",
                        )

                        return

        self.btn_save.setEnabled(
            False
        )

        self.btn_save.setText(
            "Enregistrement..."
        )

        student_id = None

        if self.student:

            student_id = self.student.get(
                "id"
            )

        self.save_thread = SaveStudentThread(

            self.student_service,

            student_data,

            student_id=student_id,

            photo_path=self.selected_photo_path,

            remove_photo=(
                self.remove_photo_requested
            )
        )

        self.save_thread.finished.connect(
            self.on_save_success
        )

        self.save_thread.error.connect(
            self.on_save_error
        )

        self.save_thread.start()

    # ========================================================
    # SUCCÈS
    # ========================================================

    def envoyer_code_actif(self):
        """Enregistre le code actif sélectionné."""
        pass
        if not self.student_id:
            return

        # code_actif_selectionne peut être None :
        # on envoie null pour désactiver tout code.

        try:

            if not self.api_client.token:
                return

            headers = {
                "Authorization": (
                    f"Bearer "
                    f"{self.api_client.token}"
                )
            }

            reponse = self.api_client.client.put(
                f"/api/students/"
                f"{self.student_id}/code-actif",
                json={
                    "inscription_id":
                        self.code_actif_selectionne,
                },
                headers=headers,
            )

            pass

            reponse.raise_for_status()

        except Exception as e:

            pass

    def on_save_success(
        self,
        result
    ):
        self.coranique_toggle.setEnabled(False)
        self.garderie_toggle.setEnabled(False)

        self.btn_save.setEnabled(
            True
        )

        self.btn_save.setText(
            "✓  Enregistrer les modifications"
            if self.student
            else "✓  Enregistrer l'élève"
        )

        matricule = result.get(
            "matricule",
            ""
        )

        nom = result.get(
            "nom",
            ""
        )

        prenom = result.get(
            "prenom",
            ""
        )

        if self.student:

            QMessageBox.information(
                self,
                "Modification réussie",
                (
                    "Les informations de l'élève "
                    "ont été modifiées avec succès.\n\n"
                    f"Matricule : {matricule}\n"
                    f"Élève : {nom} {prenom}"
                )
            )

            self.envoyer_code_actif()

            self.student_updated.emit()

        else:

            QMessageBox.information(
                self,
                "Élève enregistré",
                (
                    "L'élève a été enregistré "
                    "avec succès.\n\n"
                    f"Matricule : {matricule}\n"
                    f"Élève : {nom} {prenom}"
                )
            )

            self.student_created.emit()

    # ========================================================
    # ERREUR
    # ========================================================

    def on_save_error(
        self,
        error_message
    ):

        self.btn_save.setEnabled(
            True
        )

        self.btn_save.setText(
            "✓  Enregistrer les modifications"
            if self.student
            else "✓  Enregistrer l'élève"
        )

        QMessageBox.critical(
            self,
            "Erreur",
            (
                "Impossible d'enregistrer "
                "les informations.\n\n"
                f"{error_message}"
            )
        )




