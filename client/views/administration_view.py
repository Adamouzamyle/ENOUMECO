# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from services.api_client import APIClient
from services.settings_service import SettingsService


# ============================================================
# OUTILS
# ============================================================


def positive_id(value: Any, field_name: str) -> int:
    """Convertit une valeur en identifiant entier strictement positif."""
    try:
        identifier = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(
            f"{field_name} doit être un entier."
        ) from exc

    if identifier <= 0:
        raise ValueError(
            f"{field_name} doit être supérieur à zéro."
        )

    return identifier


def value_from_item(
    item: Optional[QTableWidgetItem],
) -> Any:
    """Retourne la donnée associée à une cellule de tableau."""
    if item is None:
        return None

    return item.data(Qt.UserRole)


# ============================================================
# DIALOGUE : CLASSE
# ============================================================


class ClassDialog(QDialog):
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        class_data: Optional[Dict[str, Any]] = None,
        categories: Optional[List[Dict[str, Any]]] = None,
    ):
        super().__init__(parent)

        self.class_data = class_data or {}
        self.categories = categories or []

        self.setWindowTitle(
            "Modifier une classe"
            if class_data
            else "Ajouter une classe"
        )
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)

        title = QLabel(
            "Modifier la classe"
            if class_data
            else "Nouvelle classe"
        )
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")
        layout.addWidget(title)

        form = QFormLayout()

        self.nom_input = QLineEdit()
        self.nom_input.setPlaceholderText(
            "Exemple : CP1"
        )

        self.category_combo = QComboBox()
        self.category_combo.setMinimumWidth(220)
        self.category_combo.addItem(
            "-- Sélectionner une catégorie --",
            None,
        )

        for category in self.categories:
            category_id = category.get("id")
            category_name = (
                category.get("nom")
                or category.get("name")
                or category.get("libelle")
                or ""
            )

            self.category_combo.addItem(
                str(category_name),
                category_id,
            )

        self.ordre_input = QSpinBox()
        self.ordre_input.setRange(0, 999)
        self.ordre_input.setValue(0)

        self.active_checkbox = QCheckBox(
            "Classe active"
        )
        self.active_checkbox.setChecked(True)

        form.addRow(
            "Nom de la classe :",
            self.nom_input,
        )
        form.addRow(
            "Catégorie :",
            self.category_combo,
        )
        form.addRow(
            "Ordre d'affichage :",
            self.ordre_input,
        )
        form.addRow(
            "",
            self.active_checkbox,
        )

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save
            | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(
            self.validate_and_accept
        )
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.load_class_data()

    def load_class_data(self) -> None:
        if not self.class_data:
            return

        self.nom_input.setText(
            str(self.class_data.get("nom", ""))
        )

        self.ordre_input.setValue(
            int(self.class_data.get("ordre", 0) or 0)
        )

        self.active_checkbox.setChecked(
            bool(
                self.class_data.get(
                    "is_active",
                    True,
                )
            )
        )

        category_id = self.class_data.get(
            "category_id"
        )

        if category_id is None:
            return

        index = self.category_combo.findData(
            category_id
        )

        if index >= 0:
            self.category_combo.setCurrentIndex(index)

    def validate_and_accept(self) -> None:
        if not self.nom_input.text().strip():
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez saisir le nom de la classe.",
            )
            return

        if self.category_combo.currentData() is None:
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez sélectionner une catégorie.",
            )
            return

        self.accept()

    def get_data(self) -> Dict[str, Any]:
        return {
            "nom": self.nom_input.text().strip(),
            "category_id": positive_id(
                self.category_combo.currentData(),
                "category_id",
            ),
            "ordre": self.ordre_input.value(),
            "is_active": self.active_checkbox.isChecked(),
        }


# ============================================================
# DIALOGUE : ANNÉE SCOLAIRE
# ============================================================


class SchoolYearDialog(QDialog):
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        year_data: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(parent)

        self.year_data = year_data or {}

        self.setWindowTitle(
            "Modifier une année scolaire"
            if year_data
            else "Ajouter une année scolaire"
        )
        self.setMinimumWidth(440)

        layout = QVBoxLayout(self)

        title = QLabel(
            "Modifier l'année scolaire"
            if year_data
            else "Nouvelle année scolaire"
        )
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")
        layout.addWidget(title)

        form = QFormLayout()

        self.libelle_input = QLineEdit()
        self.libelle_input.setPlaceholderText(
            "Exemple : 2026-2027"
        )

        self.date_debut_input = QLineEdit()
        self.date_debut_input.setPlaceholderText(
            "AAAA-MM-JJ"
        )

        self.date_fin_input = QLineEdit()
        self.date_fin_input.setPlaceholderText(
            "AAAA-MM-JJ"
        )

        self.active_checkbox = QCheckBox(
            "Année scolaire active"
        )
        self.active_checkbox.setChecked(True)

        form.addRow(
            "Libellé :",
            self.libelle_input,
        )
        form.addRow(
            "Date de début :",
            self.date_debut_input,
        )
        form.addRow(
            "Date de fin :",
            self.date_fin_input,
        )
        form.addRow(
            "",
            self.active_checkbox,
        )

        layout.addLayout(form)

        info = QLabel(
            "Les dates sont facultatives. "
            "Utilisez le format AAAA-MM-JJ."
        )
        info.setStyleSheet(
            "color: #64748B; font-size: 11px;"
        )
        info.setWordWrap(True)
        layout.addWidget(info)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save
            | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(
            self.validate_and_accept
        )
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.load_year_data()

    def load_year_data(self) -> None:
        if not self.year_data:
            return

        self.libelle_input.setText(
            str(
                self.year_data.get(
                    "libelle",
                    self.year_data.get("label", ""),
                )
                or ""
            )
        )

        self.date_debut_input.setText(
            str(
                self.year_data.get(
                    "date_debut",
                    self.year_data.get(
                        "start_date",
                        "",
                    ),
                )
                or ""
            )[:10]
        )

        self.date_fin_input.setText(
            str(
                self.year_data.get(
                    "date_fin",
                    self.year_data.get(
                        "end_date",
                        "",
                    ),
                )
                or ""
            )[:10]
        )

        self.active_checkbox.setChecked(
            bool(
                self.year_data.get(
                    "is_active",
                    True,
                )
            )
        )

    @staticmethod
    def is_valid_date(value: str) -> bool:
        if not value:
            return True

        if len(value) != 10:
            return False

        try:
            year, month, day = (
                int(part)
                for part in value.split("-")
            )

            if len(value.split("-")) != 3:
                return False

            from datetime import date

            date(year, month, day)
        except (TypeError, ValueError):
            return False

        return True

    def validate_and_accept(self) -> None:
        libelle = self.libelle_input.text().strip()
        date_debut = self.date_debut_input.text().strip()
        date_fin = self.date_fin_input.text().strip()

        if not libelle:
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez saisir le libellé.",
            )
            return

        if not self.is_valid_date(date_debut):
            QMessageBox.warning(
                self,
                "Date invalide",
                "La date de début doit être au "
                "format AAAA-MM-JJ.",
            )
            return

        if not self.is_valid_date(date_fin):
            QMessageBox.warning(
                self,
                "Date invalide",
                "La date de fin doit être au "
                "format AAAA-MM-JJ.",
            )
            return

        if (
            date_debut
            and date_fin
            and date_debut > date_fin
        ):
            QMessageBox.warning(
                self,
                "Dates invalides",
                (
                    "La date de début ne peut pas être "
                    "postérieure à la date de fin."
                ),
            )
            return

        self.accept()

    def get_data(self) -> Dict[str, Any]:
        return {
            "libelle": self.libelle_input.text().strip(),
            "date_debut": (
                self.date_debut_input.text().strip()
                or None
            ),
            "date_fin": (
                self.date_fin_input.text().strip()
                or None
            ),
            "is_active": self.active_checkbox.isChecked(),
        }
    
# ============================================================
# DIALOGUE : MATIÈRE
# ============================================================


class SubjectDialog(QDialog):
    def __init__(
        self,
        parent: Optional[QWidget] = None,
        subject_data: Optional[Dict[str, Any]] = None,
        class_categories: Optional[List[Dict[str, Any]]] = None,
        classes: Optional[List[Dict[str, Any]]] = None,
    ):
        super().__init__(parent)
        pass

        self.subject_data = subject_data or {}
        self.class_categories = class_categories or []
        self.classes = classes or []

        self.setWindowTitle(
            "Modifier une matière"
            if subject_data
            else "Ajouter une matière"
        )
        self.setMinimumWidth(540)

        layout = QVBoxLayout(self)

        title = QLabel(
            "Modifier la matière"
            if subject_data
            else "Nouvelle matière"
        )
        title.setFont(QFont("Arial", 16, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")
        layout.addWidget(title)

        form = QFormLayout()

        # Nom
        self.nom_input = QLineEdit()
        self.nom_input.setPlaceholderText("Exemple : Mathématiques")

        # Description
        self.description_input = QTextEdit()
        self.description_input.setFixedHeight(80)
        self.description_input.setPlaceholderText("Description facultative")

        # Catégorie
        self.category_combo = QComboBox()
        self.category_combo.setMinimumWidth(250)

        # Classe attribuée
        self.class_combo = QComboBox()
        self.class_combo.setMinimumWidth(250)

        # Coefficient
        self.coefficient_input = QDoubleSpinBox()
        self.coefficient_input.setRange(0.1, 100.0)
        self.coefficient_input.setDecimals(2)
        self.coefficient_input.setSingleStep(0.5)
        self.coefficient_input.setValue(1.0)

        # Ordre
        self.ordre_input = QSpinBox()
        self.ordre_input.setRange(0, 999)
        self.ordre_input.setValue(0)

        # Active
        self.active_checkbox = QCheckBox("Matière active")
        self.active_checkbox.setChecked(True)

        form.addRow("Nom de la matière :", self.nom_input)
        form.addRow("Description :", self.description_input)
        form.addRow("Catégorie de la matière :", self.category_combo)
        form.addRow("Classe attribuée :", self.class_combo)
        form.addRow("Coefficient :", self.coefficient_input)
        form.addRow("Ordre :", self.ordre_input)
        form.addRow("", self.active_checkbox)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.populate_category_combo()

        self.category_combo.currentIndexChanged.connect(
            self.populate_class_combo
        )

        self.load_subject_data()

    @staticmethod
    def same_identifier(
        left: Any,
        right: Any,
    ) -> bool:
        if left is None or right is None:
            return False
        return str(left) == str(right)

    @staticmethod
    def get_class_category_id(
        class_data: Dict[str, Any],
    ) -> Any:
        category_id = class_data.get("category_id")

        if category_id is None:
            category_id = class_data.get("categorie_id")

        if category_id is None:
            category_id = class_data.get("class_category_id")

        if category_id is None and isinstance(
            class_data.get("category"),
            dict,
        ):
            category_id = class_data["category"].get("id")

        return category_id
    
    def populate_category_combo(self) -> None:
        selected_category_id = self.subject_data.get("category_id")

        self.category_combo.blockSignals(True)
        self.category_combo.clear()

        self.category_combo.addItem(
            "-- Sélectionner une catégorie --",
            None,
        )

        for category in self.class_categories:
            category_id = category.get("id")
            category_name = (
                category.get("nom")
                or category.get("name")
                or category.get("libelle")
                or ""
            )

            self.category_combo.addItem(
                str(category_name),
                category_id,
            )

        selected_index = self.category_combo.findData(selected_category_id)
        if selected_index >= 0:
            self.category_combo.setCurrentIndex(selected_index)

        self.category_combo.blockSignals(False)

    def populate_class_combo(self) -> None:
        selected_category_id = self.category_combo.currentData()
        selected_class_id = self.subject_data.get("class_id")

        pass
        pass
        pass

        for class_data in self.classes:
            pass

        self.class_combo.blockSignals(True)
        self.class_combo.clear()

        self.class_combo.addItem(
            "-- Sélectionner une classe --",
            None,
        )

        for class_data in self.classes:
            class_category_id = self.get_class_category_id(class_data)


            self.class_combo.addItem(
                str(class_data.get("nom", "") or ""),
                class_data.get("id"),
            )

        if selected_class_id is not None:
            for index in range(self.class_combo.count()):
                combo_data = self.class_combo.itemData(index)

                if combo_data is not None and self.same_identifier(
                    combo_data,
                    selected_class_id,
                ):
                    self.class_combo.setCurrentIndex(index)
                    break

        self.class_combo.blockSignals(False)

    def load_subject_data(self) -> None:
        if not self.subject_data:
            self.populate_class_combo()
            return

        self.nom_input.setText(
            str(self.subject_data.get("nom", "") or "")
        )

        self.description_input.setPlainText(
            str(
                self.subject_data.get("description", "") or ""
            )
        )

        coefficient = self.subject_data.get("coefficient", 1.0)
        try:
            self.coefficient_input.setValue(float(coefficient or 1.0))
        except (TypeError, ValueError):
            self.coefficient_input.setValue(1.0)

        try:
            self.ordre_input.setValue(
                int(self.subject_data.get("ordre", 0) or 0)
            )
        except (TypeError, ValueError):
            self.ordre_input.setValue(0)

        self.active_checkbox.setChecked(
            bool(self.subject_data.get("is_active", True))
        )

        self.populate_class_combo()

    def validate_and_accept(self) -> None:
        if not self.nom_input.text().strip():
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez saisir le nom de la matière.",
            )
            return

        if self.category_combo.currentData() is None:
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez sélectionner la catégorie de la matière.",
            )
            return

        if self.class_combo.currentData() is None:
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez sélectionner une classe.",
            )
            return

        self.accept()

    def get_data(self) -> Dict[str, Any]:
        return {
            "nom": self.nom_input.text().strip(),
            "description": (
                self.description_input.toPlainText().strip() or None
            ),
            "category_id": positive_id(
                self.category_combo.currentData(),
                "category_id",
            ),
            "class_id": positive_id(
                self.class_combo.currentData(),
                "class_id",
            ),
            "coefficient": self.coefficient_input.value(),
            "ordre": self.ordre_input.value(),
            "is_active": self.active_checkbox.isChecked(),
        }

# ============================================================
# VUE PRINCIPALE : ADMINISTRATION
# ============================================================


class AdministrationView(QWidget):
    def __init__(
        self,
        api_client: APIClient,
    ):
        super().__init__()

        self.api_client = api_client
        self.settings_service = SettingsService(
            api_client
        )

        self.classes: List[Dict[str, Any]] = []
        self.school_years: List[Dict[str, Any]] = []
        self.subjects: List[Dict[str, Any]] = []
        self.class_subjects: List[Dict[str, Any]] = []
        self.class_evaluation_rules: List[
            Dict[str, Any]
        ] = []
        self.class_categories: List[
            Dict[str, Any]
        ] = []

        self.setup_ui()

        self.load_class_categories()
        self.load_classes()
        self.load_school_years()
        self.load_subjects()

    # ========================================================
    # INTERFACE PRINCIPALE
    # ========================================================

    def setup_ui(self) -> None:
        main_layout = QVBoxLayout(self)

        title = QLabel("Administration")
        title.setFont(QFont("Arial", 20, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")
        main_layout.addWidget(title)

        subtitle = QLabel(
            "Gérez les classes, les années scolaires, "
            "les matières et les règles d'évaluation."
        )
        subtitle.setStyleSheet(
            "color: #64748B; font-size: 13px;"
        )
        main_layout.addWidget(subtitle)
        main_layout.addSpacing(12)

        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self.setup_classes_tab()
        self.setup_school_years_tab()
        self.setup_subjects_tab()
        self.setup_class_subjects_tab()
        self.setup_evaluation_tab()

    # ========================================================
    # OUTILS GÉNÉRAUX
    # ========================================================

    @staticmethod
    def same_identifier(
        left: Any,
        right: Any,
    ) -> bool:
        if left is None or right is None:
            return False

        return str(left) == str(right)

    def category_name_from_id(
        self,
        category_id: Any,
    ) -> str:
        if category_id is None:
            return "—"

        for category in self.class_categories:
            if self.same_identifier(
                category.get("id"),
                category_id,
            ):
                return str(
                    category.get("nom")
                    or category.get("name")
                    or category.get("libelle")
                    or "—"
                )

        return "—"

    def class_name_from_id(
        self,
        class_id: Any,
    ) -> str:
        if class_id is None:
            return "—"

        for class_data in self.classes:
            if self.same_identifier(
                class_data.get("id"),
                class_id,
            ):
                return str(
                    class_data.get("nom", "—")
                    or "—"
                )

        return "—"

    @staticmethod
    def format_number(value: Any) -> str:
        if value is None:
            return "â€”"

        try:
            number = float(value)
        except (TypeError, ValueError):
            return str(value)

        if number.is_integer():
            return str(int(number))

        return (
            f"{number:.2f}"
            .rstrip("0")
            .rstrip(".")
        )

    @staticmethod
    def format_date(value: Any) -> str:
        if not value:
            return ""

        return str(value)[:10]
    @staticmethod
    def configure_table(
        table: QTableWidget,
        stretch_columns: tuple = (),
    ) -> None:
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        table.setSelectionBehavior(
            QTableWidget.SelectRows
        )

        header = table.horizontalHeader()

        for index in range(table.columnCount()):
            resize_mode = (
                QHeaderView.Stretch
                if index in stretch_columns
                else QHeaderView.ResizeToContents
            )
            header.setSectionResizeMode(
                index,
                resize_mode,
            )

    @staticmethod
    def set_table_item(
        table: QTableWidget,
        row: int,
        column: int,
        text: Any,
        user_data: Any = None,
    ) -> None:
        item = QTableWidgetItem(str(text))
        item.setData(Qt.UserRole, user_data)
        table.setItem(row, column, item)

    # ========================================================
    # ONGLET : CLASSES
    # ========================================================

    def setup_classes_tab(self) -> None:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        header = QHBoxLayout()

        title = QLabel("🏫 Gestion des classes")
        title.setFont(QFont("Arial", 15, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")

        header.addWidget(title)
        header.addStretch()

        add_button = QPushButton(
            "➕ Ajouter une classe"
        )
        add_button.clicked.connect(self.add_class)

        header.addWidget(add_button)
        layout.addLayout(header)

        info = QLabel(
            "Les classes sont utilisées pour organiser "
            "les élèves et configurer les évaluations."
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            "color: #475569; "
            "background-color: #F8FAFC; "
            "border: 1px solid #E2E8F0; "
            "border-radius: 6px; "
            "padding: 10px;"
        )
        layout.addWidget(info)

        self.classes_table = QTableWidget()
        self.classes_table.setColumnCount(5)
        self.classes_table.setHorizontalHeaderLabels(
            [
                "Classe",
                "Catégorie",
                "Ordre",
                "Statut",
                "Actions",
            ]
        )
        self.configure_table(
            self.classes_table,
            stretch_columns=(0, 1),
        )

        layout.addWidget(self.classes_table)

        self.tabs.addTab(
            widget,
            "🏫 Classes",
        )

    def populate_classes_table(self) -> None:
        self.classes_table.setRowCount(0)

        for class_data in self.classes:
            row = self.classes_table.rowCount()
            self.classes_table.insertRow(row)

            class_id = class_data.get("id")
            class_name = str(
                class_data.get("nom", "") or ""
            )
            category_name = self.category_name_from_id(
                class_data.get("category_id")
            )
            ordre = str(
                class_data.get("ordre", 0) or 0
            )
            active = bool(
                class_data.get("is_active", True)
            )

            self.set_table_item(
                self.classes_table,
                row,
                0,
                class_name,
                class_id,
            )
            self.set_table_item(
                self.classes_table,
                row,
                1,
                category_name,
            )
            self.set_table_item(
                self.classes_table,
                row,
                2,
                ordre,
            )
            self.set_table_item(
                self.classes_table,
                row,
                3,
                "Active" if active else "Inactive",
            )

            actions = QWidget()
            actions_layout = QHBoxLayout(actions)
            actions_layout.setContentsMargins(
                4,
                2,
                4,
                2,
            )

            edit_button = QPushButton("Modifier")
            edit_button.clicked.connect(
                lambda checked=False,
                data=class_data:
                self.edit_class(data)
            )

            toggle_button = QPushButton(
                "Désactiver"
                if active
                else "Activer"
            )
            toggle_button.clicked.connect(
                lambda checked=False,
                data=class_data:
                self.toggle_class(data)
            )

            delete_button = QPushButton("Supprimer")
            delete_button.clicked.connect(
                lambda checked=False,
                data=class_data:
                self.delete_class(data)
            )

            actions_layout.addWidget(edit_button)
            actions_layout.addWidget(toggle_button)
            actions_layout.addWidget(delete_button)

            self.classes_table.setCellWidget(
                row,
                4,
                actions,
            )

    def load_class_categories(self) -> None:
        try:
            self.class_categories = (
                self.settings_service
                .get_class_categories()
            )
        except Exception as error:
            self.class_categories = []
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de charger les catégories "
                    "de classes.\n\n"
                    + str(error)
                ),
            )

    def load_classes(self) -> None:
        try:
            self.classes = (
                self.settings_service
                .get_classes_settings()
            )

            self.populate_classes_table()
            self.populate_class_combos()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de charger les classes.\n\n"
                    + str(error)
                ),
            )

    def add_class(self) -> None:
        dialog = ClassDialog(
            self,
            categories=self.class_categories,
        )

        if dialog.exec() != QDialog.Accepted:
            return

        try:
            self.settings_service.create_class(
                dialog.get_data()
            )

            QMessageBox.information(
                self,
                "Succès",
                "La classe a été ajoutée avec succès.",
            )

            self.load_classes()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def edit_class(
        self,
        class_data: Dict[str, Any],
    ) -> None:
        class_id = class_data.get("id")

        if not class_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de la classe introuvable.",
            )
            return

        dialog = ClassDialog(
            self,
            class_data,
            self.class_categories,
        )

        if dialog.exec() != QDialog.Accepted:
            return

        try:
            self.settings_service.update_class(
                positive_id(class_id, "class_id"),
                dialog.get_data(),
            )

            QMessageBox.information(
                self,
                "Succès",
                "La classe a été modifiée.",
            )

            self.load_classes()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def toggle_class(
        self,
        class_data: Dict[str, Any],
    ) -> None:
        class_id = class_data.get("id")
        active = bool(
            class_data.get("is_active", True)
        )

        if not class_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de la classe introuvable.",
            )
            return

        action = "désactiver" if active else "activer"

        answer = QMessageBox.question(
            self,
            "Confirmation",
            (
                f"Voulez-vous vraiment {action} "
                f"la classe "
                f"« {class_data.get('nom', '')} » ?"
            ),
            QMessageBox.Yes | QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.settings_service.update_class(
                positive_id(class_id, "class_id"),
                {"is_active": not active},
            )

            self.load_classes()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def delete_class(
        self,
        class_data: Dict[str, Any],
    ) -> None:
        class_id = class_data.get("id")

        if not class_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de la classe introuvable.",
            )
            return

        answer = QMessageBox.question(
            self,
            "Confirmation",
            (
                "Voulez-vous vraiment supprimer "
                f"la classe « {class_data.get('nom', '')} » ?"
            ),
            QMessageBox.Yes | QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.settings_service.delete_class(
                positive_id(class_id, "class_id")
            )

            QMessageBox.information(
                self,
                "Succès",
                "La classe a été supprimée.",
            )

            self.load_classes()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    # ========================================================
    # ONGLET : ANNÉES SCOLAIRES
    # ========================================================

    def setup_school_years_tab(self) -> None:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        header = QHBoxLayout()

        title = QLabel(
            "📅 Gestion des années scolaires"
        )
        title.setFont(QFont("Arial", 15, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")

        header.addWidget(title)
        header.addStretch()

        add_button = QPushButton(
            "➕ Ajouter une année"
        )
        add_button.clicked.connect(
            self.add_school_year
        )

        header.addWidget(add_button)
        layout.addLayout(header)

        self.school_years_table = QTableWidget()
        self.school_years_table.setColumnCount(5)
        self.school_years_table.setHorizontalHeaderLabels(
            [
                "Libellé",
                "Date de début",
                "Date de fin",
                "Statut",
                "Actions",
            ]
        )
        self.configure_table(
            self.school_years_table,
            stretch_columns=(0,),
        )

        layout.addWidget(self.school_years_table)

        self.tabs.addTab(
            widget,
            "📅 Années scolaires",
        )

    def populate_school_years_table(self) -> None:
        self.school_years_table.setRowCount(0)

        for year_data in self.school_years:
            row = self.school_years_table.rowCount()
            self.school_years_table.insertRow(row)

            year_id = year_data.get("id")
            label = str(
                year_data.get(
                    "libelle",
                    year_data.get("label", ""),
                )
                or ""
            )
            date_debut = self.format_date(
                year_data.get(
                    "date_debut",
                    year_data.get("start_date", ""),
                )
            )
            date_fin = self.format_date(
                year_data.get(
                    "date_fin",
                    year_data.get("end_date", ""),
                )
            )
            active = bool(
                year_data.get("is_active", True)
            )

            self.set_table_item(
                self.school_years_table,
                row,
                0,
                label,
                year_id,
            )
            self.set_table_item(
                self.school_years_table,
                row,
                1,
                date_debut,
            )
            self.set_table_item(
                self.school_years_table,
                row,
                2,
                date_fin,
            )
            self.set_table_item(
                self.school_years_table,
                row,
                3,
                "Active" if active else "Inactive",
            )

            actions = QWidget()
            actions_layout = QHBoxLayout(actions)
            actions_layout.setContentsMargins(
                4,
                2,
                4,
                2,
            )

            edit_button = QPushButton("Modifier")
            edit_button.clicked.connect(
                lambda checked=False,
                data=year_data:
                self.edit_school_year(data)
            )

            toggle_button = QPushButton(
                "Désactiver"
                if active
                else "Activer"
            )
            toggle_button.clicked.connect(
                lambda checked=False,
                data=year_data:
                self.toggle_school_year(data)
            )

            delete_button = QPushButton("Supprimer")
            delete_button.clicked.connect(
                lambda checked=False,
                data=year_data:
                self.delete_school_year(data)
            )

            actions_layout.addWidget(edit_button)
            actions_layout.addWidget(toggle_button)
            actions_layout.addWidget(delete_button)

            self.school_years_table.setCellWidget(
                row,
                4,
                actions,
            )

    def load_school_years(self) -> None:
        try:
            self.school_years = (
                self.settings_service
                .get_school_years_settings()
            )

            self.populate_school_years_table()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de charger les années "
                    "scolaires.\n\n"
                    + str(error)
                ),
            )

    def add_school_year(self) -> None:
        dialog = SchoolYearDialog(self)

        if dialog.exec() != QDialog.Accepted:
            return

        try:
            self.settings_service.create_school_year(
                dialog.get_data()
            )

            QMessageBox.information(
                self,
                "Succès",
                "L'année scolaire a été ajoutée.",
            )

            self.load_school_years()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def edit_school_year(
        self,
        year_data: Dict[str, Any],
    ) -> None:
        year_id = year_data.get("id")

        if not year_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de l'année introuvable.",
            )
            return

        dialog = SchoolYearDialog(
            self,
            year_data,
        )

        if dialog.exec() != QDialog.Accepted:
            return

        try:
            self.settings_service.update_school_year(
                positive_id(year_id, "year_id"),
                dialog.get_data(),
            )

            QMessageBox.information(
                self,
                "Succès",
                "L'année scolaire a été modifiée.",
            )

            self.load_school_years()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def toggle_school_year(
        self,
        year_data: Dict[str, Any],
    ) -> None:
        year_id = year_data.get("id")
        active = bool(
            year_data.get("is_active", True)
        )

        if not year_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de l'année introuvable.",
            )
            return

        try:
            self.settings_service.update_school_year(
                positive_id(year_id, "year_id"),
                {"is_active": not active},
            )

            self.load_school_years()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def delete_school_year(
        self,
        year_data: Dict[str, Any],
    ) -> None:
        year_id = year_data.get("id")

        if not year_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de l'année introuvable.",
            )
            return

        label = (
            year_data.get("libelle")
            or year_data.get("label")
            or ""
        )

        answer = QMessageBox.question(
            self,
            "Confirmation",
            (
                "Voulez-vous vraiment supprimer "
                f"l'année « {label} » ?"
            ),
            QMessageBox.Yes | QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.settings_service.delete_school_year(
                positive_id(year_id, "year_id")
            )

            QMessageBox.information(
                self,
                "Succès",
                "L'année scolaire a été supprimée.",
            )

            self.load_school_years()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )
# ========================================================
# ONGLET : MATIÈRES
# ========================================================

def setup_subjects_tab(self) -> None:
    widget = QWidget()
    layout = QVBoxLayout(widget)

    header = QHBoxLayout()

    title = QLabel("📚 Gestion des matières")
    title.setFont(QFont("Arial", 15, QFont.Bold))
    title.setStyleSheet("color: #1E3A8A;")

    header.addWidget(title)
    header.addStretch()

    add_button = QPushButton("➕ Ajouter une matière")
    add_button.clicked.connect(self.add_subject)

    header.addWidget(add_button)
    layout.addLayout(header)

    self.subjects_table = QTableWidget()
    self.subjects_table.setColumnCount(4)
    self.subjects_table.setHorizontalHeaderLabels(
        [
            "Nom de la matière",
            "Coefficient",
            "Catégorie de la matière",
            "Classe attribuée",
        ]
    )
    self.configure_table(
        self.subjects_table,
        stretch_columns=(0, 2, 3),
    )

    layout.addWidget(self.subjects_table)

    self.tabs.addTab(widget, "📚 Matières")

def populate_subjects_table(self) -> None:
    self.subjects_table.setRowCount(0)

    for subject_data in self.subjects:
        row = self.subjects_table.rowCount()
        self.subjects_table.insertRow(row)

        subject_id = subject_data.get("id")
        subject_name = str(subject_data.get("nom", "") or "")

        category_name = self.category_name_from_id(
            subject_data.get("category_id")
        )

        class_name = (
            subject_data.get("class_nom")
            or subject_data.get("classe_nom")
            or ""
        )

        if not class_name:
            class_name = self.class_name_from_id(
                subject_data.get("class_id")
                or subject_data.get("classe_id")
            )

        if not class_name:
            class_name = "—"

        coefficient = subject_data.get("coefficient")

        coefficient_text = (
            self.format_number(coefficient)
            if coefficient is not None
            else "—"
        )

        self.set_table_item(
            self.subjects_table,
            row,
            0,
            subject_name,
            subject_id,
        )
        self.set_table_item(
            self.subjects_table,
            row,
            1,
            coefficient_text,
        )
        self.set_table_item(
            self.subjects_table,
            row,
            2,
            category_name,
        )
        self.set_table_item(
            self.subjects_table,
            row,
            3,
            class_name,
        )

def load_subjects(self) -> None:
    try:
        self.subjects = self.settings_service.get_subjects_settings()

        self.populate_subjects_table()

        if hasattr(self, "class_subject_combo"):
            selected_class = self.class_subject_combo.currentData()

            if isinstance(selected_class, dict):
                self.load_class_subjects()

    except Exception as error:
        QMessageBox.critical(
            self,
            "Erreur",
            "Impossible de charger les matières.\n\n" + str(error),
        )

def add_subject(self) -> None:
    dialog = SubjectDialog(
        self,
        class_categories=self.class_categories,
        classes=self.classes,
    )

    if dialog.exec() != QDialog.Accepted:
        return

    try:
        data = dialog.get_data()

        # Créer la matière + association classe + coefficient
        self.settings_service.create_subject(data)

        QMessageBox.information(
            self,
            "Succès",
            "La matière a été ajoutée.",
        )

        self.load_subjects()

    except Exception as error:
        QMessageBox.critical(
            self,
            "Erreur",
            str(error),
        )

def edit_subject(
    self,
    subject_data: Dict[str, Any],
) -> None:
    subject_id = subject_data.get("id")

    if not subject_id:
        QMessageBox.warning(
            self,
            "Erreur",
            "Identifiant de la matière introuvable.",
        )
        return

    dialog = SubjectDialog(
        self,
        subject_data,
        class_categories=self.class_categories,
        classes=self.classes,
    )

    if dialog.exec() != QDialog.Accepted:
        return

    try:
        data = dialog.get_data()

        # Modifier la matière + association classe + coefficient
        self.settings_service.update_subject(subject_id, data)

        QMessageBox.information(
            self,
            "Succès",
            "La matière a été modifiée.",
        )

        self.load_subjects()

    except Exception as error:
        QMessageBox.critical(
            self,
            "Erreur",
            str(error),
        )

    # ========================================================
    # ONGLET : DISCIPLINES PAR CLASSE
    # ========================================================

    def setup_class_subjects_tab(self) -> None:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        title = QLabel(
            "🔗 Disciplines par classe"
        )
        title.setFont(QFont("Arial", 15, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")
        layout.addWidget(title)

        info = QLabel(
            "Sélectionnez une classe pour consulter "
            "les matières associées."
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            "color: #475569; "
            "background-color: #F8FAFC; "
            "border: 1px solid #E2E8F0; "
            "border-radius: 6px; "
            "padding: 10px;"
        )
        layout.addWidget(info)

        selection_layout = QHBoxLayout()
        selection_layout.addWidget(
            QLabel("Classe :")
        )

        self.class_subject_combo = QComboBox()
        self.class_subject_combo.setMinimumWidth(260)
        self.class_subject_combo.currentIndexChanged.connect(
            self.load_class_subjects
        )
        selection_layout.addWidget(
            self.class_subject_combo
        )

        selection_layout.addStretch()

        refresh_button = QPushButton(
            "🔄 Actualiser"
        )
        refresh_button.clicked.connect(
            self.load_class_subjects
        )
        selection_layout.addWidget(refresh_button)

        layout.addLayout(selection_layout)

        self.class_subjects_table = QTableWidget()
        self.class_subjects_table.setColumnCount(5)
        self.class_subjects_table.setHorizontalHeaderLabels(
            [
                "Matière",
                "Description",
                "Ordre",
                "Coefficient",
                "Association",
            ]
        )
        self.configure_table(
            self.class_subjects_table,
            stretch_columns=(0, 1),
        )
        layout.addWidget(self.class_subjects_table)

        self.class_subjects_summary = QLabel(
            "Aucune classe sélectionnée."
        )
        self.class_subjects_summary.setStyleSheet(
            "color: #475569; font-weight: bold;"
        )
        layout.addWidget(self.class_subjects_summary)

        self.tabs.addTab(
            widget,
            "🔗 Disciplines par classe",
        )

    def populate_class_combos(self) -> None:
        combos: List[QComboBox] = []

        if hasattr(self, "class_subject_combo"):
            combos.append(self.class_subject_combo)

        if hasattr(self, "evaluation_class_combo"):
            combos.append(self.evaluation_class_combo)

        for combo in combos:
            current_data = combo.currentData()
            current_id = (
                current_data.get("id")
                if isinstance(current_data, dict)
                else current_data
            )

            combo.blockSignals(True)
            combo.clear()

            combo.addItem(
                "-- Sélectionner une classe --",
                None,
            )

            for class_data in self.classes:
                combo.addItem(
                    str(class_data.get("nom", "") or ""),
                    class_data,
                )

            if current_id is not None:
                for index in range(combo.count()):
                    combo_data = combo.itemData(index)

                    if (
                        isinstance(combo_data, dict)
                        and self.same_identifier(
                            combo_data.get("id"),
                            current_id,
                        )
                    ):
                        combo.setCurrentIndex(index)
                        break

            combo.blockSignals(False)

        if hasattr(self, "evaluation_class_combo"):
            self.update_evaluation_mode()

    def load_class_subjects(self) -> None:
        if not hasattr(self, "class_subject_combo"):
            return

        class_data = (
            self.class_subject_combo.currentData()
        )

        if not isinstance(class_data, dict):
            self.class_subjects = []
            self.class_subjects_table.setRowCount(0)
            self.class_subjects_summary.setText(
                "Aucune classe sélectionnée."
            )
            return

        class_id = class_data.get("id")

        if class_id is None:
            return

        try:
            self.class_subjects = (
                self.settings_service
                .get_subjects_by_class(
                    positive_id(class_id, "class_id")
                )
            )

            self.populate_class_subjects_table(
                class_data
            )

        except Exception as error:
            self.class_subjects = []
            self.class_subjects_table.setRowCount(0)
            self.class_subjects_summary.setText(
                "Erreur de chargement."
            )

            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de charger les matières "
                    "de cette classe.\n\n"
                    + str(error)
                ),
            )

    def populate_class_subjects_table(
        self,
        class_data: Dict[str, Any],
    ) -> None:
        self.class_subjects_table.setRowCount(0)

        associations: Dict[int, Dict[str, Any]] = {}

        for association in self.class_subjects:
            subject_id = association.get("subject_id")

            if subject_id is None:
                subject = association.get("subject")

                if isinstance(subject, dict):
                    subject_id = subject.get("id")

            try:
                if subject_id is not None:
                    associations[int(subject_id)] = association
            except (TypeError, ValueError):
                continue

        selected_category_id = class_data.get(
            "category_id"
        )

        active_subjects = [
            subject
            for subject in self.subjects
            if subject.get("is_active", True)
            and self.same_identifier(
                subject.get("category_id"),
                selected_category_id,
            )
        ]

        for subject_data in active_subjects:
            subject_id = subject_data.get("id")

            if subject_id is None:
                continue

            try:
                association = associations.get(
                    int(subject_id)
                )
            except (TypeError, ValueError):
                association = None

            row = self.class_subjects_table.rowCount()
            self.class_subjects_table.insertRow(row)

            coefficient = (
                association.get("coefficient", 1.0)
                if association
                else "—"
            )

            self.set_table_item(
                self.class_subjects_table,
                row,
                0,
                subject_data.get("nom", ""),
                subject_id,
            )
            self.set_table_item(
                self.class_subjects_table,
                row,
                1,
                subject_data.get(
                    "description",
                    "",
                )
                or "",
            )
            self.set_table_item(
                self.class_subjects_table,
                row,
                2,
                subject_data.get("ordre", 0),
            )
            self.set_table_item(
                self.class_subjects_table,
                row,
                3,
                (
                    self.format_number(coefficient)
                    if coefficient != "—"
                    else coefficient
                ),
            )

            if association:
                button = QPushButton("✓ Associée")
                button.clicked.connect(
                    lambda checked=False,
                    data=association:
                    self.remove_subject_from_class(data)
                )
            else:
                button = QPushButton("+ Associer")
                button.clicked.connect(
                    lambda checked=False,
                    sid=subject_id:
                    self.add_subject_to_class(sid)
                )

            self.class_subjects_table.setCellWidget(
                row,
                4,
                button,
            )

        class_name = str(
            class_data.get("nom", "") or ""
        )

        self.class_subjects_summary.setText(
            f"Classe : {class_name} • "
            f"{len(associations)} matière(s) associée(s)"
        )

    def add_subject_to_class(
        self,
        subject_id: Any,
    ) -> None:
        class_data = (
            self.class_subject_combo.currentData()
        )

        if not isinstance(class_data, dict):
            QMessageBox.warning(
                self,
                "Classe requise",
                "Veuillez sélectionner une classe.",
            )
            return

        class_id = class_data.get("id")

        try:
            self.settings_service.create_class_subject(
                {
                    "classe_id": positive_id(
                        class_id,
                        "classe_id",
                    ),
                    "subject_id": positive_id(
                        subject_id,
                        "subject_id",
                    ),
                    "ordre": 0,
                    "coefficient": 1.0,
                    "is_active": True,
                }
            )

            self.load_class_subjects()
            self.load_subjects()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible d'associer la matière.\n\n"
                    + str(error)
                ),
            )

    def remove_subject_from_class(
        self,
        association: Dict[str, Any],
    ) -> None:
        association_id = association.get("id")

        if association_id is None:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de l'association introuvable.",
            )
            return

        answer = QMessageBox.question(
            self,
            "Confirmation",
            (
                "Voulez-vous retirer cette matière "
                "de la classe ?"
            ),
            QMessageBox.Yes | QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.settings_service.delete_class_subject(
                positive_id(
                    association_id,
                    "association_id",
                )
            )

            self.load_class_subjects()
            self.load_subjects()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de retirer la matière.\n\n"
                    + str(error)
                ),
            )

    # ========================================================
    # ONGLET : ÉVALUATIONS PAR CLASSE
    # ========================================================

    def setup_evaluation_tab(self) -> None:
        widget = QWidget()
        layout = QVBoxLayout(widget)

        title = QLabel(
            "📊 Évaluations par classe"
        )
        title.setFont(QFont("Arial", 15, QFont.Bold))
        title.setStyleSheet("color: #1E3A8A;")
        layout.addWidget(title)

        info = QLabel(
            "Pour la maternelle, utilisez un code qualitatif. "
            "Pour le primaire et le collège, utilisez une "
            "plage de notes et une appréciation."
        )
        info.setWordWrap(True)
        info.setStyleSheet(
            "color: #475569; "
            "background-color: #F8FAFC; "
            "border: 1px solid #E2E8F0; "
            "border-radius: 6px; "
            "padding: 10px;"
        )
        layout.addWidget(info)

        form_group = QGroupBox(
            "➕ Nouvelle règle d'évaluation"
        )
        form_layout = QFormLayout(form_group)

        self.evaluation_class_combo = QComboBox()
        self.evaluation_class_combo.setMinimumWidth(260)
        self.evaluation_class_combo.currentIndexChanged.connect(
            self.update_evaluation_mode
        )
        form_layout.addRow(
            "Classe :",
            self.evaluation_class_combo,
        )

        self.evaluation_code_combo = QComboBox()
        self.evaluation_code_combo.addItem(
            "-- Sélectionner --",
            None,
        )

        for code in ("A", "B", "C", "E"):
            self.evaluation_code_combo.addItem(
                code,
                code,
            )

        form_layout.addRow(
            "Code qualitatif :",
            self.evaluation_code_combo,
        )

        self.evaluation_min_spin = QDoubleSpinBox()
        self.evaluation_min_spin.setRange(0.0, 20.0)
        self.evaluation_min_spin.setDecimals(1)
        self.evaluation_min_spin.setSingleStep(0.5)
        self.evaluation_min_spin.setValue(0.0)
        form_layout.addRow(
            "Note minimale :",
            self.evaluation_min_spin,
        )

        self.evaluation_max_spin = QDoubleSpinBox()
        self.evaluation_max_spin.setRange(0.0, 20.0)
        self.evaluation_max_spin.setDecimals(1)
        self.evaluation_max_spin.setSingleStep(0.5)
        self.evaluation_max_spin.setValue(20.0)
        form_layout.addRow(
            "Note maximale :",
            self.evaluation_max_spin,
        )

        self.evaluation_appreciation_input = QLineEdit()
        self.evaluation_appreciation_input.setPlaceholderText(
            "Exemple : Très bien"
        )
        form_layout.addRow(
            "Appréciation :",
            self.evaluation_appreciation_input,
        )

        self.evaluation_order_spin = QSpinBox()
        self.evaluation_order_spin.setRange(0, 999)
        self.evaluation_order_spin.setValue(0)
        form_layout.addRow(
            "Ordre :",
            self.evaluation_order_spin,
        )

        self.evaluation_active_checkbox = QCheckBox(
            "Règle active"
        )
        self.evaluation_active_checkbox.setChecked(True)
        form_layout.addRow(
            "",
            self.evaluation_active_checkbox,
        )

        self.evaluation_save_button = QPushButton(
            "💾 Enregistrer la règle"
        )
        self.evaluation_save_button.clicked.connect(
            self.save_class_evaluation_rule
        )
        form_layout.addRow(
            "",
            self.evaluation_save_button,
        )

        layout.addWidget(form_group)

        self.evaluation_table = QTableWidget()
        self.evaluation_table.setColumnCount(6)
        self.evaluation_table.setHorizontalHeaderLabels(
            [
                "Classe",
                "Note ou code",
                "Appréciation",
                "Ordre",
                "Statut",
                "Actions",
            ]
        )
        self.configure_table(
            self.evaluation_table,
            stretch_columns=(0, 2),
        )
        layout.addWidget(self.evaluation_table)

        self.tabs.addTab(
            widget,
            "📊 Évaluations",
        )

        self.populate_class_combos()
        self.load_class_evaluation_rules()
        self.update_evaluation_mode()

    def get_class_category(
        self,
        class_data: Dict[str, Any],
    ) -> str:
        category_id = class_data.get("category_id")

        return self.category_name_from_id(
            category_id
        ).strip().lower()

    def is_maternelle(
        self,
        class_data: Dict[str, Any],
    ) -> bool:
        return (
            "maternelle"
            in self.get_class_category(class_data)
        )

    def update_evaluation_mode(self) -> None:
        class_data = (
            self.evaluation_class_combo.currentData()
        )

        enabled = isinstance(class_data, dict)

        self.evaluation_appreciation_input.setEnabled(
            enabled
        )
        self.evaluation_order_spin.setEnabled(enabled)
        self.evaluation_active_checkbox.setEnabled(
            enabled
        )
        self.evaluation_save_button.setEnabled(enabled)

        if not enabled:
            self.evaluation_code_combo.setEnabled(False)
            self.evaluation_min_spin.setEnabled(False)
            self.evaluation_max_spin.setEnabled(False)
            return

        maternelle = self.is_maternelle(class_data)

        self.evaluation_code_combo.setEnabled(
            maternelle
        )
        self.evaluation_min_spin.setEnabled(
            not maternelle
        )
        self.evaluation_max_spin.setEnabled(
            not maternelle
        )

        if maternelle:
            self.evaluation_min_spin.setValue(0.0)
            self.evaluation_max_spin.setValue(0.0)
        else:
            self.evaluation_code_combo.setCurrentIndex(0)

            if self.evaluation_max_spin.value() <= 0:
                self.evaluation_max_spin.setValue(20.0)

    def save_class_evaluation_rule(self) -> None:
        class_data = (
            self.evaluation_class_combo.currentData()
        )

        if not isinstance(class_data, dict):
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez sélectionner une classe.",
            )
            return

        class_id = class_data.get("id")
        appreciation = (
            self.evaluation_appreciation_input
            .text()
            .strip()
        )

        if not class_id:
            QMessageBox.warning(
                self,
                "Information",
                "Identifiant de classe introuvable.",
            )
            return

        if not appreciation:
            QMessageBox.warning(
                self,
                "Information",
                "Veuillez saisir une appréciation.",
            )
            return

        payload = {
            "classe_id": positive_id(
                class_id,
                "classe_id",
            ),
            "code": None,
            "note_min": None,
            "note_max": None,
            "appreciation": appreciation,
            "ordre": self.evaluation_order_spin.value(),
            "is_active": (
                self.evaluation_active_checkbox.isChecked()
            ),
        }

        if self.is_maternelle(class_data):
            code = self.evaluation_code_combo.currentData()

            if not code:
                QMessageBox.warning(
                    self,
                    "Information",
                    "Veuillez sélectionner un code.",
                )
                return

            payload["code"] = str(code)
        else:
            note_min = self.evaluation_min_spin.value()
            note_max = self.evaluation_max_spin.value()

            if note_min > note_max:
                QMessageBox.warning(
                    self,
                    "Plage incorrecte",
                    (
                        "La note minimale ne peut pas "
                        "dépasser la note maximale."
                    ),
                )
                return

            payload["note_min"] = float(note_min)
            payload["note_max"] = float(note_max)

        try:
            self.settings_service.create_class_evaluation_rule(
                payload
            )

            QMessageBox.information(
                self,
                "Succès",
                "La règle d'évaluation a été enregistrée.",
            )

            self.reset_evaluation_form()
            self.load_class_evaluation_rules()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def reset_evaluation_form(self) -> None:
        self.evaluation_code_combo.setCurrentIndex(0)
        self.evaluation_min_spin.setValue(0.0)
        self.evaluation_max_spin.setValue(20.0)
        self.evaluation_appreciation_input.clear()
        self.evaluation_order_spin.setValue(0)
        self.evaluation_active_checkbox.setChecked(True)

    def load_class_evaluation_rules(self) -> None:
        self.evaluation_table.setRowCount(0)

        try:
            self.class_evaluation_rules = (
                self.settings_service
                .get_class_evaluation_rules()
            )

            for rule in self.class_evaluation_rules:
                self.add_evaluation_row(rule)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de charger les règles "
                    "d'évaluation.\n\n"
                    + str(error)
                ),
            )

    def add_evaluation_row(
        self,
        rule: Dict[str, Any],
    ) -> None:
        row = self.evaluation_table.rowCount()
        self.evaluation_table.insertRow(row)

        rule_id = rule.get("id")
        class_name = str(
            rule.get(
                "classe_nom",
                rule.get("class_nom", ""),
            )
            or ""
        )

        code = rule.get("code")

        if code:
            note_or_code = str(code)
        else:
            note_min = rule.get("note_min")
            note_max = rule.get("note_max")

            if note_min is None or note_max is None:
                note_or_code = "—"
            else:
                note_or_code = (
                    f"{self.format_number(note_min)}"
                    f" - "
                    f"{self.format_number(note_max)}"
                )

        appreciation = str(
            rule.get("appreciation", "") or ""
        )
        ordre = str(rule.get("ordre", 0) or 0)
        active = bool(rule.get("is_active", True))

        self.set_table_item(
            self.evaluation_table,
            row,
            0,
            class_name,
            rule_id,
        )
        self.set_table_item(
            self.evaluation_table,
            row,
            1,
            note_or_code,
        )
        self.set_table_item(
            self.evaluation_table,
            row,
            2,
            appreciation,
        )
        self.set_table_item(
            self.evaluation_table,
            row,
            3,
            ordre,
        )
        self.set_table_item(
            self.evaluation_table,
            row,
            4,
            "Active" if active else "Inactive",
        )

        actions = QWidget()
        actions_layout = QHBoxLayout(actions)
        actions_layout.setContentsMargins(
            4,
            2,
            4,
            2,
        )

        toggle_button = QPushButton(
            "Désactiver" if active else "Activer"
        )
        toggle_button.clicked.connect(
            lambda checked=False,
            data=rule:
            self.toggle_evaluation_rule(data)
        )

        delete_button = QPushButton("Supprimer")
        delete_button.clicked.connect(
            lambda checked=False,
            data=rule:
            self.delete_evaluation_rule(data)
        )

        actions_layout.addWidget(toggle_button)
        actions_layout.addWidget(delete_button)

        self.evaluation_table.setCellWidget(
            row,
            5,
            actions,
        )

    def toggle_evaluation_rule(
        self,
        rule: Dict[str, Any],
    ) -> None:
        rule_id = rule.get("id")
        active = bool(rule.get("is_active", True))

        if not rule_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de règle introuvable.",
            )
            return

        try:
            self.settings_service.update_class_evaluation_rule(
                positive_id(rule_id, "rule_id"),
                {"is_active": not active},
            )

            self.load_class_evaluation_rules()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )

    def delete_evaluation_rule(
        self,
        rule: Dict[str, Any],
    ) -> None:
        rule_id = rule.get("id")

        if not rule_id:
            QMessageBox.warning(
                self,
                "Erreur",
                "Identifiant de règle introuvable.",
            )
            return

        answer = QMessageBox.question(
            self,
            "Confirmation",
            "Voulez-vous supprimer cette règle ?",
            QMessageBox.Yes | QMessageBox.No,
        )

        if answer != QMessageBox.Yes:
            return

        try:
            self.settings_service.delete_class_evaluation_rule(
                positive_id(rule_id, "rule_id")
            )

            self.load_class_evaluation_rules()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                str(error),
            )



