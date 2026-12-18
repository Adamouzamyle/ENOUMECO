# -*- coding: utf-8 -*-


from __future__ import annotations


import re

from typing import Any, Dict, List, Optional


from PySide6.QtGui import QColor
from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QStackedWidget,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

import openpyxl

from services.settings_service import SettingsService


# ==========================================================
# WIDGET DE SECTION
# ==========================================================


class SettingSection(QWidget):
    add_clicked = Signal()
    edit_clicked = Signal()
    delete_clicked = Signal()


    def __init__(
        self,
        title: str,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)


        self.title = title
        self.init_ui()


    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(0, 0, 0, 0)


        header_layout = QHBoxLayout()


        self.lbl_title = QLabel(self.title)
        self.lbl_title.setFont(
            QFont("Arial", 14, QFont.Bold)
        )
        self.lbl_title.setStyleSheet(
            "color: #2c3e50;"
        )


        header_layout.addWidget(self.lbl_title)
        header_layout.addStretch()


        self.btn_add = QPushButton("➕ Ajouter")
        self.btn_add.clicked.connect(
            self.add_clicked.emit
        )
        header_layout.addWidget(self.btn_add)


        layout.addLayout(header_layout)


        self.table = QTableWidget()
        self.table.setColumnCount(0)
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(
            QTableWidget.SelectRows
        )
        self.table.setSelectionMode(
            QTableWidget.SingleSelection
        )
        self.table.setEditTriggers(
            QTableWidget.NoEditTriggers
        )


        self.table.setStyleSheet(
            """
            QTableWidget {
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                gridline-color: #ecf0f1;
                background-color: white;
            }


            QTableWidget::item {
                padding: 8px;
            }


            QHeaderView::section {
                background-color: #34495e;
                color: white;
                padding: 8px;
                border: none;
                font-weight: bold;
            }
            """
        )


        self.table.itemSelectionChanged.connect(
            self._update_action_buttons
        )


        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText(
            "🔍 Rechercher une matière…"
        )
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(
            self.filtrer_lignes
        )

        layout.addWidget(self.search_input)
        layout.addWidget(self.table)


        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()


        self.btn_edit = QPushButton(
            "✏️ Modifier"
        )
        self.btn_edit.setEnabled(False)
        self.btn_edit.clicked.connect(
            self.edit_clicked.emit
        )


        self.btn_delete = QPushButton(
            "🗑️ Supprimer"
        )
        self.btn_delete.setEnabled(False)
        self.btn_delete.clicked.connect(
            self.delete_clicked.emit
        )


        buttons_layout.addWidget(
            self.btn_edit
        )
        buttons_layout.addWidget(
            self.btn_delete
        )


        layout.addLayout(buttons_layout)


    def filtrer_lignes(self, texte):
        """Affiche uniquement les lignes contenant le texte saisi."""
        texte = str(texte or "").strip().lower()

        for row in range(self.table.rowCount()):
            if not texte:
                self.table.setRowHidden(row, False)
                continue

            correspond = False

            for column in range(self.table.columnCount()):
                item = self.table.item(row, column)

                if item is None:
                    continue

                if texte in item.text().lower():
                    correspond = True
                    break

            self.table.setRowHidden(row, not correspond)

    def set_columns(
        self,
        columns: List[str],
    ):
        self.table.setColumnCount(
            len(columns)
        )
        self.table.setHorizontalHeaderLabels(
            columns
        )


        header = self.table.horizontalHeader()


        for column in range(len(columns)):
            header.setSectionResizeMode(
                column,
                QHeaderView.Stretch,
            )


    def add_row(
        self,
        data: List[Any],
        row_data: Optional[Dict[str, Any]] = None,
    ):
        row = self.table.rowCount()
        self.table.insertRow(row)


        for column, value in enumerate(data):
            if column >= self.table.columnCount():
                break


            item = QTableWidgetItem(
                "" if value is None else str(value)
            )


            item.setTextAlignment(Qt.AlignCenter)
            
            if row_data is not None:
                item.setData(
                    Qt.UserRole,
                    row_data,
                )


            self.table.setItem(
                row,
                column,
                item,
            )


    def clear_table(self):
        self.table.setRowCount(0)
        self.enable_actions(False)


    def get_selected_row(
        self,
    ) -> Optional[int]:
        selected = self.table.selectedItems()


        if not selected:
            return None


        return selected[0].row()


    def get_selected_data(
        self,
    ) -> Optional[Dict[str, Any]]:
        row = self.get_selected_row()


        if row is None:
            return None


        item = self.table.item(row, 0)


        if item is None:
            return None


        data = item.data(Qt.UserRole)


        return data if isinstance(data, dict) else None


    def enable_actions(
        self,
        enabled: bool,
    ):
        self.btn_edit.setEnabled(enabled)
        self.btn_delete.setEnabled(enabled)


    def _update_action_buttons(self):
        self.enable_actions(
            self.get_selected_row() is not None
        )


# ==========================================================
# FORMULAIRE CLASSE
# ==========================================================


class ClassForm(QWidget):
    save_requested = Signal(dict)
    back_requested = Signal()


    def __init__(
        self,
        api_client,
        class_data: Optional[Dict[str, Any]] = None,
        categories: Optional[
            List[Dict[str, Any]]
        ] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)


        self.api_client = api_client
        self.class_data = class_data or {}
        self.categories = categories or []
        self.is_edit_mode = bool(class_data)


        self.init_ui()


    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(
            20,
            20,
            20,
            20,
        )


        title = (
            "Modifier la classe"
            if self.is_edit_mode
            else "Ajouter une classe"
        )


        title_label = QLabel(title)
        title_label.setFont(
            QFont("Arial", 16, QFont.Bold)
        )
        title_label.setStyleSheet(
            "color: #2c3e50;"
        )
        layout.addWidget(title_label)


        form_layout = QFormLayout()
        form_layout.setSpacing(10)


        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText(
            "Exemple : CP1"
        )


        if self.class_data:
            self.input_name.setText(
                str(
                    self.class_data.get(
                        "nom",
                        "",
                    )
                )
            )


        form_layout.addRow(
            "Nom de la classe :",
            self.input_name,
        )


        self.combo_category = QComboBox()
        self.combo_category.addItem(
            "-- Sélectionner une catégorie --",
            None,
        )


        if self.categories:
            self._fill_category_combo(self.categories)
        else:
            self._load_categories_and_fill_combo()


        if self.class_data:
            category_id = self.class_data.get(
                "category_id"
            )


            index = self.combo_category.findData(
                category_id
            )


            if index >= 0:
                self.combo_category.setCurrentIndex(
                    index
                )


        form_layout.addRow(
            "Catégorie :",
            self.combo_category,
        )


        self.combo_level = QComboBox()
        self.combo_level.addItems(
            [
                "",
                "A",
                "B",
                "C",
                "D",
                "E",
            ]
        )


        if self.class_data:
            level = str(
                self.class_data.get(
                    "niveau",
                    "",
                )
                or ""
            )


            index = self.combo_level.findText(
                level
            )


            if index >= 0:
                self.combo_level.setCurrentIndex(
                    index
                )


        form_layout.addRow(
            "Niveau :",
            self.combo_level,
        )


        self.order_input = QSpinBox()
        self.order_input.setRange(0, 999)
        self.order_input.setValue(
            int(
                self.class_data.get(
                    "ordre",
                    0,
                )
            )
            if self.class_data
            else 0
        )


        form_layout.addRow(
            "Ordre :",
            self.order_input,
        )


        self.active_checkbox = QCheckBox(
            "Classe active"
        )
        self.active_checkbox.setChecked(
            bool(
                self.class_data.get(
                    "is_active",
                    True,
                )
            )
            if self.class_data
            else True
        )


        form_layout.addRow(
            "",
            self.active_checkbox,
        )


        layout.addLayout(form_layout)


        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()


        back_button = QPushButton("⬅️ Retour")
        back_button.clicked.connect(
            self.back_requested.emit
        )


        save_button = QPushButton(
            "💾 Enregistrer"
        )
        save_button.clicked.connect(
            self.on_save
        )


        buttons_layout.addWidget(back_button)
        buttons_layout.addWidget(save_button)


        layout.addLayout(buttons_layout)




    def _fill_category_combo(self, categories: List[Dict[str, Any]]):
        for category in categories:
            category_id = category.get("id")
            category_name = (
                category.get("nom")
                or category.get("name")
                or category.get("libelle")
                or ""
            )


            if category_id is not None:
                self.combo_category.addItem(
                    str(category_name),
                    int(category_id),
                )



    def _load_categories_and_fill_combo(self):
        try:
            data = self.api_client.request(
                "GET",
                "/api/class-categories",
                authenticated=True,
            )


            if isinstance(data, list):
                self.categories = data
                self._fill_category_combo(data)
            else:
                QMessageBox.warning(
                    self,
                    "Erreur de format",
                    "Les catégories reçues ne sont pas au format attendu.",
                )
        except Exception as e:
            QMessageBox.warning(
                self,
                "Erreur de connexion",
                f"Impossible de charger les catégories : {e}",
            )


    def on_save(self):
        name = self.input_name.text().strip()
        category_id = self.combo_category.currentData()
        level = self.combo_level.currentText().strip() or None


        if not name:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Le nom de la classe est obligatoire.",
            )
            return


        if category_id is None:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Veuillez sélectionner une catégorie.",
            )
            return


        payload = {
            "nom": name,
            "category_id": int(category_id),
            "niveau": level,
            "ordre": self.order_input.value(),
            "is_active": self.active_checkbox.isChecked(),
        }


        if self.is_edit_mode:
            payload["id"] = self.class_data.get("id")


        self.save_requested.emit(payload)


# ==========================================================
# FORMULAIRE ANNÉE SCOLAIRE
# ==========================================================


class SchoolYearForm(QWidget):
    save_requested = Signal(dict)
    back_requested = Signal()


    def __init__(
        self,
        api_client,
        year_data: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)


        self.api_client = api_client
        self.year_data = year_data or {}
        self.is_edit_mode = bool(year_data)


        self.init_ui()


    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(
            20,
            20,
            20,
            20,
        )


        title = (
            "Modifier l'année scolaire"
            if self.is_edit_mode
            else "Ajouter une année scolaire"
        )


        title_label = QLabel(title)
        title_label.setFont(
            QFont("Arial", 16, QFont.Bold)
        )
        title_label.setStyleSheet(
            "color: #2c3e50;"
        )
        layout.addWidget(title_label)


        form_layout = QFormLayout()
        form_layout.setSpacing(10)


        self.input_label = QLineEdit()
        self.input_label.setPlaceholderText(
            "Exemple : 2026-2027"
        )


        if self.year_data:
            self.input_label.setText(
                str(
                    self.year_data.get(
                        "libelle",
                        self.year_data.get(
                            "label",
                            "",
                        ),
                    )
                )
            )


        form_layout.addRow(
            "Libellé :",
            self.input_label,
        )


        self.date_start = QDateEdit()
        self.date_start.setCalendarPopup(True)
        self.date_start.setDisplayFormat(
            "dd/MM/yyyy"
        )


        self.date_end = QDateEdit()
        self.date_end.setCalendarPopup(True)
        self.date_end.setDisplayFormat(
            "dd/MM/yyyy"
        )


        start_date = self.parse_date(
            self.year_data.get(
                "date_debut"
            )
        )


        end_date = self.parse_date(
            self.year_data.get(
                "date_fin"
            )
        )


        self.date_start.setDate(
            start_date
            or QDate.currentDate()
        )
        self.date_end.setDate(
            end_date
            or QDate.currentDate().addDays(365)
        )


        form_layout.addRow(
            "Date de début :",
            self.date_start,
        )
        form_layout.addRow(
            "Date de fin :",
            self.date_end,
        )


        self.active_checkbox = QCheckBox(
            "Année scolaire active"
        )
        self.active_checkbox.setChecked(
            bool(
                self.year_data.get(
                    "is_active",
                    True,
                )
            )
            if self.year_data
            else True
        )


        form_layout.addRow(
            "",
            self.active_checkbox,
        )


        layout.addLayout(form_layout)


        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()


        back_button = QPushButton("⬅️ Retour")
        back_button.clicked.connect(
            self.back_requested.emit
        )


        save_button = QPushButton(
            "💾 Enregistrer"
        )
        save_button.clicked.connect(
            self.on_save
        )


        buttons_layout.addWidget(back_button)
        buttons_layout.addWidget(save_button)


        layout.addLayout(buttons_layout)


    @staticmethod
    def parse_date(
        value: Any,
    ) -> Optional[QDate]:
        if not value:
            return None


        text = str(value)[:10]


        parsed = QDate.fromString(
            text,
            "dd-MM-yyyy",
        )


        return parsed if parsed.isValid() else None


    def on_save(self):
        label = self.input_label.text().strip()


        if not label:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Le libellé est obligatoire.",
            )
            return


        start_date = self.date_start.date()
        end_date = self.date_end.date()


        if start_date > end_date:
            QMessageBox.warning(
                self,
                "Dates invalides",
                (
                    "La date de début ne peut pas être "
                    "postérieure à la date de fin."
                ),
            )
            return


        payload = {
            "libelle": label,
            "date_debut": start_date.toString(
                "dd-MM-yyyy"
            ),
            "date_fin": end_date.toString(
                "dd-MM-yyyy"
            ),
            "is_active": self.active_checkbox.isChecked(),
        }


        if self.is_edit_mode:
            payload["id"] = self.year_data.get("id")


        self.save_requested.emit(payload)


# ==========================================================
# FORMULAIRE MATIÈRE
# ==========================================================



class SubjectForm(QWidget):
    save_requested = Signal(dict)
    back_requested = Signal()



    def __init__(
        self,
        api_client,
        subject_data: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)



        self.api_client = api_client
        self.subject_data = subject_data or {}
        self.categories: List[Dict[str, Any]] = []
        self.classes: List[Dict[str, Any]] = []
        self.is_edit_mode = bool(subject_data)
        self.existing_class_ids: List[int] = []

        if self.is_edit_mode and self.subject_data.get("classes"):
            self.existing_class_ids = [
                int(c.get("class_id"))
                for c in self.subject_data["classes"]
                if c.get("class_id") is not None
            ]


        self.init_ui()



    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(
            20,
            20,
            20,
            20,
        )



        title = (
            "Modifier la matière"
            if self.is_edit_mode
            else "Ajouter une matière"
        )



        title_label = QLabel(title)
        title_label.setFont(
            QFont("Arial", 16, QFont.Bold)
        )
        title_label.setStyleSheet(
            "color: #2c3e50;"
        )
        layout.addWidget(title_label)



        form_layout = QFormLayout()
        form_layout.setSpacing(10)



        self.input_name = QLineEdit()
        self.input_name.setPlaceholderText(
            "Exemple : Mathématiques"
        )



        if self.subject_data:
            self.input_name.setText(
                str(
                    self.subject_data.get(
                        "nom",
                        "",
                    )
                )
            )



        form_layout.addRow(
            "Nom de la matière :",
            self.input_name,
        )



        self.input_description = QLineEdit()
        self.input_description.setPlaceholderText(
            "Exemple : Français, Arabe, Mathématique, Eveil"
        )



        if self.subject_data:
            self.input_description.setText(
                str(
                    self.subject_data.get(
                        "description",
                        "",
                    )
                    or ""
                )
            )



        form_layout.addRow(
            "Description :",
            self.input_description,
        )



        self.combo_category = QComboBox()
        self.combo_category.addItem(
            "-- Sélectionner une catégorie --",
            None,
        )
        self._load_categories_and_fill_combo()



        if self.subject_data:
            category_id = self.subject_data.get(
                "category_id"
            )



            index = self.combo_category.findData(
                category_id
            )



            if index >= 0:
                self.combo_category.setCurrentIndex(
                    index
                )



        form_layout.addRow(
            "Catégorie de la matière :",
            self.combo_category,
        )



        self.combo_coefficient = QComboBox()
        for i in range(1, 8):
            self.combo_coefficient.addItem(
                str(i),
                i,
            )



        if self.subject_data:
            coeff = self.subject_data.get(
                "coefficient",
                1,
            )



            if coeff is not None:
                index = self.combo_coefficient.findData(
                    int(coeff)
                )



                if index >= 0:
                    self.combo_coefficient.setCurrentIndex(
                        index
                    )



        form_layout.addRow(
            "Coefficient :",
            self.combo_coefficient,
        )

                # --------------------------------------------------
        # Classes disponibles (filtrées par catégorie)
        # --------------------------------------------------



        from PySide6.QtWidgets import QScrollArea, QFrame
        self.scroll_classes = QScrollArea()
        self.scroll_classes.setWidgetResizable(True)
        self.scroll_classes.setMaximumHeight(150)
        self.frame_classes = QFrame()
        self.layout_classes = QVBoxLayout(self.frame_classes)
        self.scroll_classes.setWidget(self.frame_classes)
        self.classes_checkboxes = {}
        self._load_classes_and_fill_combo()



        form_layout.addRow(
            "Classes disponibles :",
            self.scroll_classes,
        )



        # --------------------------------------------------
        # Bouton pour ajouter la classe sélectionnée
        # --------------------------------------------------



        self.btn_add_class = QPushButton("➕ Affecter les classes cochées")
        self.btn_add_class.clicked.connect(
            self.on_add_class
        )



        form_layout.addRow(
            "",
            self.btn_add_class,
        )



        # --------------------------------------------------
        # Liste des classes affectées
        # --------------------------------------------------



        self.list_classes = QListWidget()
        self.list_classes.setMaximumHeight(150)

        for classe in self.classes:
            classe_id = classe.get("id")

            if classe_id in self.existing_class_ids:
                item = QListWidgetItem(
                    str(
                        classe.get("nom")
                        or classe.get("name")
                        or ""
                    )
                )
                item.setData(Qt.UserRole, int(classe_id))
                self.list_classes.addItem(item)


        form_layout.addRow(
            "Classes affectées :",
            self.list_classes,
        )



        # --------------------------------------------------
        # Bouton pour retirer une classe
        # --------------------------------------------------



        self.btn_remove_class = QPushButton("➖ Retirer la classe sélectionnée")
        self.btn_remove_class.clicked.connect(
            self.on_remove_class
        )



        form_layout.addRow(
            "",
            self.btn_remove_class,
        )

        

        self.spin_order = QSpinBox()
        self.spin_order.setRange(0, 999)
        self.spin_order.setValue(
            int(
                self.subject_data.get(
                    "ordre",
                    0,
                )
            )
            if self.subject_data
            else 0
        )



        form_layout.addRow(
            "Ordre :",
            self.spin_order,
        )



        self.active_checkbox = QCheckBox(
            "Matière active"
        )
        self.active_checkbox.setChecked(
            bool(
                self.subject_data.get(
                    "is_active",
                    True,
                )
            )
            if self.subject_data
            else True
        )



        form_layout.addRow(
            "",
            self.active_checkbox,
        )



        layout.addLayout(form_layout)



        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()



        back_button = QPushButton("⬅️ Retour")
        back_button.clicked.connect(
            self.back_requested.emit
        )



        save_button = QPushButton(
            "💾 Enregistrer"
        )
        save_button.clicked.connect(
            self.on_save
        )



        buttons_layout.addWidget(back_button)
        buttons_layout.addWidget(save_button)



        layout.addLayout(buttons_layout)

        self._on_category_changed()



    def _fill_category_combo(self, categories: List[Dict[str, Any]]):
        for category in categories:
            category_id = category.get("id")
            category_name = (
                category.get("nom")
                or category.get("name")
                or category.get("libelle")
                or ""
            )



            if category_id is not None:
                self.combo_category.addItem(
                    str(category_name),
                    int(category_id),
                )



    def _on_category_changed(self):
        """Desactive le coefficient lorsque la categorie est Maternelle."""
        categorie = (
            self.combo_category.currentText().strip().lower()
        )

        if categorie == "maternelle":
            self.combo_coefficient.setEnabled(False)
        else:
            self.combo_coefficient.setEnabled(True)

    def _load_categories_and_fill_combo(self):
        try:
            data = self.api_client.request(
                "GET",
                "/api/class-categories",
                authenticated=True,
            )



            if isinstance(data, list):
                self.categories = data
                self._fill_category_combo(data)
            else:
                QMessageBox.warning(
                    self,
                    "Erreur de format",
                    "Les catégories reçues ne sont pas au format attendu.",
                )
        except Exception as e:
            QMessageBox.warning(
                self,
                "Erreur de connexion",
                f"Impossible de charger les catégories : {e}",
            )



    def _load_classes_and_fill_combo(self):
        try:
            data = self.api_client.request(
                "GET",
                "/api/classes-settings",
                authenticated=True,
            )



            if isinstance(data, list):
                self.classes = data
                self._filter_classes()
            else:
                QMessageBox.warning(
                    self,
                    "Erreur de format",
                    "Les classes reçues ne sont pas au format attendu.",
                )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur de chargement des classes",
                str(e),
            )



    def _filter_classes(self):
        from PySide6.QtWidgets import QCheckBox
        selected_category_id = self.combo_category.currentData()

        while self.layout_classes.count():
            item = self.layout_classes.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        self.classes_checkboxes = {}

        for cls in self.classes:
            class_id = cls.get("id")
            class_name = cls.get("nom") or cls.get("name") or ""
            if class_id is None:
                continue
            cb = QCheckBox(str(class_name))
            if int(class_id) in self.existing_class_ids:
                cb.setChecked(True)
            self.classes_checkboxes[int(class_id)] = cb
            self.layout_classes.addWidget(cb)

    def on_add_class(self):
        ajoutees = 0
        for classe_id, cb in self.classes_checkboxes.items():
            if not cb.isChecked():
                continue
            deja = any(
                self.list_classes.item(i).data(Qt.UserRole) == classe_id
                for i in range(self.list_classes.count())
            )
            if deja:
                continue
            item = QListWidgetItem(cb.text())
            item.setData(Qt.UserRole, classe_id)
            self.list_classes.addItem(item)
            ajoutees += 1
        if ajoutees == 0:
            QMessageBox.warning(
                self,
                "Aucune classe",
                "Cochez au moins une classe non déjà affectée.",
            )
        else:
            QMessageBox.information(
                self,
                "Succès",
                str(ajoutees) + " classe(s) affectée(s) à la matière.",
            )

    def on_remove_class(self):
        selected_item = self.list_classes.currentItem()



        if selected_item is None:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez sélectionner une classe à retirer.",
            )
            return



        self.list_classes.takeItem(
            self.list_classes.row(selected_item)
        )

    def on_save(self):
        name = self.input_name.text().strip()



        if not name:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Le nom de la matière est obligatoire.",
            )
            return



        payload = {
            "nom": name,
            "description": self.input_description.text().strip() or None,
            "category_id": self.combo_category.currentData(),
            "coefficient": self.combo_coefficient.currentData(),
            "classes_affectees": [
                self.list_classes.item(i).data(Qt.UserRole)
                for i in range(self.list_classes.count())
            ],
            "ordre": self.spin_order.value(),
            "is_active": self.active_checkbox.isChecked(),
        }



        if self.is_edit_mode:
            payload["id"] = self.subject_data.get("id")



        self.save_requested.emit(payload)

# ==========================================================
# FORMULAIRE : RÈGLE D'ÉVALUATION
# ==========================================================


class EvaluationForm(QDialog):
    """
    Formulaire d'ajout ou de modification d'une règle.
    """


    def __init__(
        self,
        parent: Optional[QWidget] = None,
        classes: Optional[List[Dict[str, Any]]] = None,
        rule_data: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(parent)


        self.classes = classes or []
        self.rule_data = rule_data or {}


        self.setWindowTitle(
            "Modifier une règle" if rule_data else "Ajouter une règle"
        )
        self.setMinimumWidth(520)


        layout = QVBoxLayout(self)
        form_layout = QFormLayout()


        from PySide6.QtWidgets import QScrollArea, QFrame
        self.checkbox_filtre_primaire = QCheckBox("Primaire")
        self.checkbox_filtre_maternelle = QCheckBox("Maternelle")
        filtres_layout = QHBoxLayout()
        filtres_layout.addWidget(self.checkbox_filtre_primaire)
        filtres_layout.addWidget(self.checkbox_filtre_maternelle)
        filtres_layout.addStretch()
        form_layout.addRow("Classe :", filtres_layout)

        self.scroll_classes = QScrollArea()
        self.scroll_classes.setWidgetResizable(True)
        self.scroll_classes.setMaximumHeight(120)
        self.frame_classes = QFrame()
        self.layout_classes = QVBoxLayout(self.frame_classes)
        self.scroll_classes.setWidget(self.frame_classes)
        self.classes_checkboxes = {}
        self.classes_categorie = {}

        for class_data in self.classes:
            if not isinstance(class_data, dict):
                continue
            class_id = class_data.get("id")
            if class_id is None:
                continue
            cb = QCheckBox(str(class_data.get("nom", "")))
            self.classes_checkboxes[int(class_id)] = cb
            self.classes_categorie[int(class_id)] = class_data
            self.layout_classes.addWidget(cb)
            cb.toggled.connect(self.update_mode)

        self.checkbox_filtre_primaire.toggled.connect(
            self._filtrer_classes_evaluation
        )
        self.checkbox_filtre_maternelle.toggled.connect(
            self._filtrer_classes_evaluation
        )

        form_layout.addRow("", self.scroll_classes)

        self.appreciations_maternelle = {}
        appreciations_labels = [
            "Acquis avec Excellence",
            "Acquis",
            "En voie d'acquisition",
            "Non acquis",
        ]
        appreciations_layout = QHBoxLayout()
        for label in appreciations_labels:
            cb = QCheckBox(label)
            self.appreciations_maternelle[label] = cb
            appreciations_layout.addWidget(cb)
        appreciations_layout.addStretch()
        self.row_appreciations = appreciations_layout
        form_layout.addRow(
            "Appréciations (Maternelle) :",
            appreciations_layout,
        )
        self._maj_visibilite_appreciations()


        self.code_combo = QComboBox()
        self.code_combo.addItem("-- Aucun code --", None)


        for code in ("A", "B", "C", "E"):
            self.code_combo.addItem(code, code)


        form_layout.addRow("Code qualitatif :", self.code_combo)


        self.note_min_input = QDoubleSpinBox()
        self.note_min_input.setRange(0.0, 10.0)
        self.note_min_input.setDecimals(2)
        self.note_min_input.setSingleStep(0.5)
        self.note_min_input.setValue(0.0)


        form_layout.addRow("Note minimale :", self.note_min_input)


        self.note_max_input = QDoubleSpinBox()
        self.note_max_input.setRange(0.0, 10.0)
        self.note_max_input.setDecimals(2)
        self.note_max_input.setSingleStep(0.5)
        self.note_max_input.setValue(10.0)


        form_layout.addRow("Note maximale :", self.note_max_input)


        from PySide6.QtWidgets import QButtonGroup
        self.appreciations_layout = QHBoxLayout()
        self.appreciation_checkboxes = {}
        self.appreciation_group = QButtonGroup(self)
        self.appreciation_group.setExclusive(True)

        for libelle in (
            "Faible", "Nul", "Passable", "Assez-bien",
            "Bien", "Très-bien", "Excellent",
        ):
            cb = QCheckBox(libelle)
            self.appreciation_group.addButton(cb)
            self.appreciation_checkboxes[libelle] = cb
            self.appreciations_layout.addWidget(cb)

        form_layout.addRow("Appréciation :", self.appreciations_layout)


        self.order_input = QSpinBox()
        self.order_input.setRange(0, 999)
        self.order_input.setValue(0)


        form_layout.addRow("Ordre :", self.order_input)


        self.active_checkbox = QCheckBox("Règle active")
        self.active_checkbox.setChecked(True)


        form_layout.addRow("", self.active_checkbox)


        layout.addLayout(form_layout)


        self.info_label = QLabel()
        self.info_label.setWordWrap(True)
        self.info_label.setStyleSheet(
            "color: #475569; "
            "background-color: #F8FAFC; "
            "border: 1px solid #E2E8F0; "
            "border-radius: 6px; "
            "padding: 9px;"
        )
        layout.addWidget(self.info_label)


        buttons = QDialogButtonBox(
            QDialogButtonBox.Save | QDialogButtonBox.Cancel
        )
        buttons.accepted.connect(self.validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)


        if rule_data:
            self.load_rule_data(rule_data)


        self.update_mode()


    def _tout_selectionner_classes(self):
        for class_id, cb in self.classes_checkboxes.items():
            if cb.isVisible():
                cb.setChecked(True)

    def _filtrer_classes_evaluation(self):
        filtre_primaire = self.checkbox_filtre_primaire.isChecked()
        filtre_maternelle = self.checkbox_filtre_maternelle.isChecked()
        filtre_actif = filtre_primaire or filtre_maternelle

        for class_id, cb in self.classes_checkboxes.items():
            class_data = self.classes_categorie.get(class_id, {})
            category_name = str(
                class_data.get(
                    "category_nom",
                    class_data.get(
                        "categorie",
                        class_data.get("category_name", ""),
                    ),
                ) or ""
            ).strip().lower()
            category_id = class_data.get("category_id")

            est_maternelle = (
                "maternelle" in category_name or category_id == 1
            )
            est_primaire = (
                "primaire" in category_name or category_id == 2
            )

            visible = True
            if filtre_primaire and not filtre_maternelle:
                visible = est_primaire
            elif filtre_maternelle and not filtre_primaire:
                visible = est_maternelle

            cb.setVisible(visible)
            if filtre_actif:
                cb.setChecked(visible)
            elif not visible:
                cb.setChecked(False)

        self._maj_visibilite_appreciations()

    def _maj_visibilite_appreciations(self):
        maternelle_active = (
            self.checkbox_filtre_maternelle.isChecked()
        )
        primaire_active = (
            self.checkbox_filtre_primaire.isChecked()
        )
        maternelle_only = maternelle_active and not primaire_active
        primaire_only = primaire_active and not maternelle_active

        for cb in getattr(
            self, "appreciations_maternelle", {}
        ).values():
            cb.setVisible(maternelle_active)
            cb.setEnabled(not primaire_only)
            if primaire_only:
                cb.setChecked(False)

        for cb in getattr(
            self, "appreciation_checkboxes", {}
        ).values():
            cb.setEnabled(not maternelle_only)
            if maternelle_only:
                cb.setChecked(False)

    def load_rule_data(self, rule_data: Dict[str, Any]):
        class_id = rule_data.get("classe_id")

        for cid, cb in self.classes_checkboxes.items():
            cb.setChecked(cid == class_id)


        code = str(rule_data.get("code", "") or "").strip().upper()


        if code:
            code_index = self.code_combo.findData(code)
            if code_index >= 0:
                self.code_combo.setCurrentIndex(code_index)


        note_min = rule_data.get("note_min")
        note_max = rule_data.get("note_max")


        if note_min is not None:
            self.note_min_input.setValue(float(note_min))


        if note_max is not None:
            self.note_max_input.setValue(float(note_max))


        appreciation = str(
            rule_data.get("appreciation", "") or ""
        ).strip()
        for libelle, cb in self.appreciation_checkboxes.items():
            cb.setChecked(libelle.lower() == appreciation.lower())


        self.order_input.setValue(int(rule_data.get("ordre", 0)))


        self.active_checkbox.setChecked(
            bool(rule_data.get("is_active", True))
        )


    def is_maternelle(self) -> bool:
        class_ids = [
            cid for cid, cb in self.classes_checkboxes.items()
            if cb.isChecked()
        ]
        if not class_ids:
            return False
        for class_data in self.classes:
            if class_data.get("id") == class_ids[0]:
                category_name = str(
                    class_data.get(
                        "category_nom",
                        class_data.get(
                            "categorie",
                            class_data.get("category_name", ""),
                        ),
                    ) or ""
                ).strip().lower()
                category_id = class_data.get("category_id")
                return (
                    "maternelle" in category_name
                    or category_id == 1
                )
        return False

    def update_mode(self):
        classes_cochees = [
            cid for cid, cb in self.classes_checkboxes.items()
            if cb.isChecked()
        ]
        if not classes_cochees:
            self.code_combo.setEnabled(False)
            self.note_min_input.setEnabled(False)
            self.note_max_input.setEnabled(False)
            self.info_label.setText("Cochez au moins une classe.")
            return

        if self.is_maternelle():
            self.code_combo.setEnabled(True)
            self.note_min_input.setEnabled(False)
            self.note_max_input.setEnabled(False)
            self.info_label.setText(
                "Classe maternelle : évaluation qualitative "
                "(A, B, C ou E)."
            )
        else:
            self.code_combo.setEnabled(False)
            self.note_min_input.setEnabled(True)
            self.note_max_input.setEnabled(True)
            self.info_label.setText(
                "Évaluation numérique : notes sur 10."
            )

    def validate_and_accept(self):
        classes_cochees = [
            cid for cid, cb in self.classes_checkboxes.items()
            if cb.isChecked()
        ]
        if not classes_cochees:
            QMessageBox.warning(
                self, "Information", "Cochez au moins une classe."
            )
            return

        maternelle_only = (
            self.checkbox_filtre_maternelle.isChecked()
            and not self.checkbox_filtre_primaire.isChecked()
        )
        if maternelle_only:
            appreciations_maternelle = (
                self._get_appreciations_maternelle_selectionnees()
            )
            if not appreciations_maternelle:
                QMessageBox.warning(
                    self,
                    "Information",
                    "Cochez au moins une appréciation maternelle.",
                )
                return
        else:
            appreciation = self._get_appreciation_selectionnee()
            if not appreciation:
                QMessageBox.warning(
                    self, "Information", "Cochez une appréciation."
                )
                return

        if not self.is_maternelle():
            note_min = self.note_min_input.value()
            note_max = self.note_max_input.value()
            if note_min > note_max:
                QMessageBox.warning(
                    self,
                    "Plage incorrecte",
                    "La note minimale ne peut pas dépasser la note maximale.",
                )
                return

        self.accept()


    def get_data(self) -> List[Dict[str, Any]]:
        classes_cochees = [
            cid for cid, cb in self.classes_checkboxes.items()
            if cb.isChecked()
        ]
        if not classes_cochees:
            raise ValueError("Cochez au moins une classe.")

        maternelle_only = (
            self.checkbox_filtre_maternelle.isChecked()
            and not self.checkbox_filtre_primaire.isChecked()
        )
        if maternelle_only:
            appreciation = ", ".join(
                self._get_appreciations_maternelle_selectionnees()
            )
        else:
            appreciation = self._get_appreciation_selectionnee()

        regles = []
        for class_id in classes_cochees:
            data = {
                "classe_id": int(class_id),
                "code": None,
                "note_min": None,
                "note_max": None,
                "appreciation": appreciation,
                "ordre": self.order_input.value(),
                "is_active": self.active_checkbox.isChecked(),
            }
            if self.is_maternelle():
                data["code"] = self.code_combo.currentData()
            else:
                data["note_min"] = float(self.note_min_input.value())
                data["note_max"] = float(self.note_max_input.value())
            regles.append(data)
        return regles

    def _get_appreciations_maternelle_selectionnees(self):
        selection = []
        for libelle, cb in self.appreciations_maternelle.items():
            if cb.isChecked():
                selection.append(libelle)
        return selection

    def _get_appreciation_selectionnee(self):
        for libelle, cb in self.appreciation_checkboxes.items():
            if cb.isChecked():
                return libelle
        return ""

# ==========================================================
# FORMULAIRE ENSEIGNANT
# ==========================================================

class TeacherForm(QWidget):
    save_requested = Signal(dict)
    back_requested = Signal()



    def __init__(
        self,
        api_client,
        teacher_data: Optional[Dict[str, Any]] = None,
        classes: Optional[List[Dict[str, Any]]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)



        self.api_client = api_client
        self.teacher_data = teacher_data or {}
        self.classes = classes or []
        self.is_edit_mode = bool(teacher_data)
        self.existing_matieres: List[str] = []

        if self.is_edit_mode and self.teacher_data.get("matieres"):
            self.existing_matieres = [
                m.strip()
                for m in str(self.teacher_data["matieres"]).split(",")
                if m.strip()
            ]


        self.init_ui()



    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(
            20,
            20,
            20,
            20,
        )



        title = (
            "Modifier l'enseignant"
            if self.is_edit_mode
            else "Ajouter un enseignant"
        )



        title_label = QLabel(title)
        title_label.setFont(
            QFont("Arial", 16, QFont.Bold)
        )
        title_label.setStyleSheet(
            "color: #2c3e50;"
        )
        layout.addWidget(title_label)



        form_layout = QFormLayout()
        form_layout.setSpacing(10)

        self.input_matricule = QLineEdit()
        self.input_matricule.setPlaceholderText(
            "Sera généré automatiquement (EN-0000)"
        )



        if self.is_edit_mode:
            self.input_matricule.setText(
                str(
                    self.teacher_data.get(
                        "matricule",
                        "",
                    )
                )
            )
            self.input_matricule.setEnabled(True)
        else:
            self.input_matricule.setEnabled(False)



        form_layout.addRow(
            "Matricule :",
            self.input_matricule,
        )



        self.input_nom = QLineEdit()
        self.input_nom.setPlaceholderText(
            "Exemple : ADAMOU"
        )



        if self.teacher_data:
            self.input_nom.setText(
                str(
                    self.teacher_data.get(
                        "nom",
                        "",
                    )
                )
            )



        form_layout.addRow(
            "Nom :",
            self.input_nom,
        )



        self.input_prenom = QLineEdit()
        self.input_prenom.setPlaceholderText(
            "Exemple : ZAMYLE"
        )



        if self.teacher_data:
            self.input_prenom.setText(
                str(
                    self.teacher_data.get(
                        "prenom",
                        "",
                    )
                )
            )



        form_layout.addRow(
            "Prénom :",
            self.input_prenom,
        )



        self.input_telephone = QLineEdit()
        self.input_telephone.setPlaceholderText(
            "Exemple : +269 000 00 00 "
        )



        if self.teacher_data:
            self.input_telephone.setText(
                str(
                    self.teacher_data.get(
                        "telephone",
                        "",
                    )
                    or ""
                )
            )



        form_layout.addRow(
            "Téléphone :",
            self.input_telephone,
        )



        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText(
            "Exemple : enseignant@ecole.com"
        )



        if self.teacher_data:
            self.input_email.setText(
                str(
                    self.teacher_data.get(
                        "email",
                        "",
                    )
                    or ""
                )
            )



        form_layout.addRow(
            "Email :",
            self.input_email,
        )

        self.input_numero_compte = QLineEdit()
        self.input_numero_compte.setPlaceholderText(
            "Exemple : 1234567890"
        )
        if self.is_edit_mode:
            self.input_numero_compte.setText(
                str(self.teacher_data.get("numero_compte", "") or "")
            )
        form_layout.addRow("N° de Compte :", self.input_numero_compte)

        self.input_salaire_net = QLineEdit()
        self.input_salaire_net.setPlaceholderText(
            "Exemple : 250000 (en KMF)"
        )

        if self.teacher_data:
            salaire = self.teacher_data.get("salaire_net")
            if salaire is not None:
                self.input_salaire_net.setText(str(int(salaire)))

        form_layout.addRow(
            "Salaire net (KMF) :",
            self.input_salaire_net,
        )



        self.input_diplome_1 = QLineEdit()
        self.input_diplome_1.setPlaceholderText(
            "Diplôme 1"
        )



        if self.teacher_data:
            self.input_diplome_1.setText(
                str(
                    self.teacher_data.get(
                        "diplome_1",
                        "",
                    )
                    or ""
                )
            )



        form_layout.addRow(
            "Diplômes :",
            self.input_diplome_1,
        )

        self.input_date_recrutee = QDateEdit()
        self.input_date_recrutee.setCalendarPopup(True)
        self.input_date_recrutee.setDisplayFormat("dd/MM/yyyy")
        if self.is_edit_mode and self.teacher_data.get("date_recrutee"):
            date_str = str(self.teacher_data["date_recrutee"])[:10]
            try:
                annee, mois, jour = date_str.split("-")
                self.input_date_recrutee.setDate(
                    QDate(int(annee), int(mois), int(jour))
                )
            except Exception:
                pass
        form_layout.addRow(
            "Date recrutée :",
            self.input_date_recrutee,
        )












        from PySide6.QtWidgets import QScrollArea, QFrame
        self.scroll_classes = QScrollArea()
        self.scroll_classes.setWidgetResizable(True)
        self.scroll_classes.setMaximumHeight(150)
        self.frame_classes = QFrame()
        self.layout_classes = QVBoxLayout(self.frame_classes)
        self.scroll_classes.setWidget(self.frame_classes)
        self.classes_checkboxes = {}



        classes_deja_affectees = []
        if self.teacher_data:
            if isinstance(self.teacher_data.get("classes_ids"), list):
                classes_deja_affectees = [
                    int(c) for c in self.teacher_data["classes_ids"]
                ]
            elif self.teacher_data.get("classe_id") is not None:
                classes_deja_affectees = [
                    int(self.teacher_data["classe_id"])
                ]

        for classe in self.classes:
            classe_id = classe.get("id")
            classe_nom = (
                classe.get("nom")
                or classe.get("name")
                or ""
            )
            if classe_id is None:
                continue
            cb = QCheckBox(str(classe_nom))
            cb.setChecked(int(classe_id) in classes_deja_affectees)
            self.classes_checkboxes[int(classe_id)] = cb
            self.layout_classes.addWidget(cb)
            cb.toggled.connect(self._filter_subjects)



        form_layout.addRow(
            "Classes affectées :",
            self.scroll_classes,
        )
        # --------------------------------------------------
        # Descriptions de matières (cases à cocher)
        # --------------------------------------------------




        # --------------------------------------------------
        # Matières disponibles (filtrées par descriptions)
        # --------------------------------------------------



        from PySide6.QtWidgets import QScrollArea, QFrame
        self.scroll_matieres = QScrollArea()
        self.scroll_matieres.setWidgetResizable(True)
        self.scroll_matieres.setMaximumHeight(150)
        self.frame_matieres = QFrame()
        self.layout_matieres = QVBoxLayout(self.frame_matieres)
        self.scroll_matieres.setWidget(self.frame_matieres)
        self.matieres_checkboxes = {}



        self._load_subjects_and_fill_combo()



        form_layout.addRow(
            "Matières disponibles :",
            self.scroll_matieres,
        )



        # --------------------------------------------------
        # Bouton pour ajouter la matière sélectionnée
        # --------------------------------------------------



        self.btn_add_matiere = QPushButton("➕ Affecter les matières cochées")
        self.btn_add_matiere.clicked.connect(
            self.on_add_matiere
        )



        form_layout.addRow(
            "",
            self.btn_add_matiere,
        )



        # --------------------------------------------------
        # Liste des matières affectées
        # --------------------------------------------------



        self.list_matieres = QListWidget()
        self.list_matieres.setMaximumHeight(150)
        
        for matiere_nom in self.existing_matieres:
            item = QListWidgetItem(matiere_nom)
            item.setData(Qt.UserRole, matiere_nom)
            self.list_matieres.addItem(item)

        form_layout.addRow(
            "Matières affectées :",
            self.list_matieres,
        )



        # --------------------------------------------------
        # Bouton pour retirer une matière
        # --------------------------------------------------



        self.btn_remove_matiere = QPushButton("➖ Retirer la matière sélectionnée")
        self.btn_remove_matiere.clicked.connect(
            self.on_remove_matiere
        )



        form_layout.addRow(
            "",
            self.btn_remove_matiere,
        )

        self.active_checkbox = QCheckBox(
            "Enseignant actif"
        )
        self.active_checkbox.setChecked(
            bool(
                self.teacher_data.get(
                    "is_active",
                    True,
                )
            )
            if self.teacher_data
            else True
        )



        form_layout.addRow(
            "",
            self.active_checkbox,
        )



        layout.addLayout(form_layout)



        buttons_layout = QHBoxLayout()
        buttons_layout.addStretch()



        back_button = QPushButton("⬅️ Retour")
        back_button.clicked.connect(
            self.back_requested.emit
        )



        save_button = QPushButton(
            "💾 Enregistrer"
        )
        save_button.clicked.connect(
            self.on_save
        )



        buttons_layout.addWidget(back_button)
        buttons_layout.addWidget(save_button)



        layout.addLayout(buttons_layout)

    def _load_subjects_and_fill_combo(self):
        try:
            data = self.api_client.request(
                "GET",
                "/api/subjects",
                authenticated=True,
            )



            if isinstance(data, list):
                self.subjects_data = data
                self._filter_subjects()
            else:
                self.subjects_data = []



        except Exception:
            self.subjects_data = []



    def _filter_subjects(self):
        pass
        selected_descriptions = []






        from PySide6.QtWidgets import QCheckBox
        while self.layout_matieres.count():
            item = self.layout_matieres.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self.matieres_checkboxes = {}

        class_ids = [
            cid for cid, cb in self.classes_checkboxes.items()
            if cb.isChecked()
        ]

        subjects = []
        vus = set()
        is_maternelle = False

        for class_id in class_ids:
            try:
                data = self.api_client.request(
                    "GET",
                    f"/api/classes/{int(class_id)}/subjects",
                    authenticated=True,
                )
                if isinstance(data, list):
                    pass
                    for subject in data:
                        if not isinstance(subject, dict):
                            continue
                        sid = (
                            subject.get("subject_id")
                            or subject.get("id")
                        )
                        if sid is None or sid in vus:
                            continue
                        vus.add(sid)
                        subjects.append(subject)
            except Exception as error:
                pass

        for subject in subjects:
            if not isinstance(subject, dict):
                continue

            subject_id = (
                subject.get("subject_id")
                or subject.get("id")
            )
            subject_nom = (
                subject.get("subject_nom")
                or subject.get("nom")
                or ""
            )

            if not subject_nom:
                for s in getattr(self, "subjects_data", []):
                    if (
                        s.get("id") == subject_id
                        or s.get("subject_id") == subject_id
                    ):
                        subject_nom = (
                            s.get("nom")
                            or s.get("subject_nom")
                            or ""
                        )
                        break

            if subject_id is None:
                continue

            if selected_descriptions and not is_maternelle:
                description = str(
                    subject.get("description", "")
                    or ""
                ).strip().lower()

                matched = any(
                    selected.lower() in description
                    for selected in selected_descriptions
                )

                if not matched:
                    continue

            cb = QCheckBox(str(subject_nom))
            cb.setChecked(True)
            self.matieres_checkboxes[int(subject_id)] = cb
            self.layout_matieres.addWidget(cb)

        # fin du remplissage des cases
        if getattr(self, "is_edit_mode", False):
            noms_affectes = {
                self.list_matieres.item(i).text()
                for i in range(self.list_matieres.count())
            }
            for cb in self.matieres_checkboxes.values():
                cb.setChecked(cb.text() in noms_affectes)

    def on_add_matiere(self):
        ajoutees = 0
        for matiere_id, cb in self.matieres_checkboxes.items():
            if not cb.isChecked():
                continue
            deja = any(
                self.list_matieres.item(i).data(Qt.UserRole) == matiere_id
                for i in range(self.list_matieres.count())
            )
            if deja:
                continue
            item = QListWidgetItem(cb.text())
            item.setData(Qt.UserRole, matiere_id)
            self.list_matieres.addItem(item)
            ajoutees += 1
        if ajoutees == 0:
            QMessageBox.warning(
                self,
                "Aucune matière",
                "Cochez au moins une matière non déjà affectée.",
            )
        else:
            QMessageBox.information(
                self,
                "Succès",
                str(ajoutees) + " matière(s) affectée(s) à l'enseignant.",
            )
        return
        matiere_id = self.combo_matiere.currentData()
        matiere_nom = self.combo_matiere.currentText()



        if matiere_id is None:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez sélectionner une matière à ajouter.",
            )
            return



        for index in range(self.list_matieres.count()):
            item = self.list_matieres.item(index)
            item_data = item.data(Qt.UserRole)



            if item_data == matiere_id:
                QMessageBox.warning(
                    self,
                    "Doublon",
                    "Cette matière est déjà affectée à l'enseignant.",
                )
                return



        item = QListWidgetItem(matiere_nom)
        item.setData(Qt.UserRole, matiere_id)
        self.list_matieres.addItem(item)

        self.combo_matiere.setCurrentIndex(0)



    def on_remove_matiere(self):
        selected_item = self.list_matieres.currentItem()



        if selected_item is None:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez sélectionner une matière à retirer.",
            )
            return



        self.list_matieres.takeItem(
            self.list_matieres.row(selected_item)
        )

    def on_save(self):
        nom = self.input_nom.text().strip()
        prenom = self.input_prenom.text().strip()



        if not nom or not prenom:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Le nom et le prénom sont obligatoires.",
            )
            return



        payload = {
            "nom": nom,
            "prenom": prenom,
            "telephone": self.input_telephone.text().strip() or None,
            "email": self.input_email.text().strip() or None,
            "salaire_net": (
                float(
                    "".join(
                        ch for ch in self.input_salaire_net.text()
                        if ch.isdigit()
                    )
                )
                if "".join(
                    ch for ch in self.input_salaire_net.text()
                    if ch.isdigit()
                )
                else None
            ),
            "diplome_1": self.input_diplome_1.text().strip() or None,
            "numero_compte": (
                self.input_numero_compte.text().strip() or None
            ),
            "diplome_2": (
                self.input_diplome_2.text().strip() or None
            ) if hasattr(self, "input_diplome_2") else None,
            "diplome_3": (
                self.input_diplome_3.text().strip() or None
            ) if hasattr(self, "input_diplome_3") else None,
            "diplome_4": (
                self.input_diplome_4.text().strip() or None
            ) if hasattr(self, "input_diplome_4") else None,
            "classes_ids": [
                cid for cid, cb in self.classes_checkboxes.items()
                if cb.isChecked()
            ],
            "classe_id": (
                [
                    cid for cid, cb in self.classes_checkboxes.items()
                    if cb.isChecked()
                ][0]
                if any(cb.isChecked() for cb in self.classes_checkboxes.values())
                else None
            ),
            "matricule": self.input_matricule.text().strip() or None,
            "matieres": [
                self.list_matieres.item(i).text()
                for i in range(self.list_matieres.count())
            ],
            "is_active": self.active_checkbox.isChecked(),
        }



        if self.is_edit_mode:
            payload["id"] = self.teacher_data.get("id")



        self.save_requested.emit(payload)

# ==========================================================
# FORMULAIRE EMPLOYE ENOUMECO
# ==========================================================


class EmployeeForm(QWidget):
    save_requested = Signal(dict)
    back_requested = Signal()

    def __init__(
        self,
        api_client,
        employee_data: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)
        self.api_client = api_client
        self.employee_data = employee_data or {}
        self.is_edit_mode = bool(employee_data)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        titre = (
            "Modifier l'employé Enoumeco"
            if self.is_edit_mode
            else "Ajouter un employé Enoumeco"
        )
        label_titre = QLabel(f"<h2>{titre}</h2>")
        layout.addWidget(label_titre)

        form_layout = QFormLayout()
        form_layout.setSpacing(12)

        self.input_matricule = QLineEdit()
        self.input_matricule.setPlaceholderText(
            "Généré automatiquement"
        )
        self.input_matricule.setReadOnly(True)
        if self.is_edit_mode:
            self.input_matricule.setText(
                str(self.employee_data.get("matricule", "") or "")
            )
        form_layout.addRow("Matricule :", self.input_matricule)

        self.input_nom = QLineEdit()
        self.input_nom.setPlaceholderText("Nom de l'employé")
        if self.is_edit_mode:
            self.input_nom.setText(
                str(self.employee_data.get("nom", "") or "")
            )
        form_layout.addRow("Nom :", self.input_nom)

        self.input_prenom = QLineEdit()
        self.input_prenom.setPlaceholderText("Prénom de l'employé")
        if self.is_edit_mode:
            self.input_prenom.setText(
                str(self.employee_data.get("prenom", "") or "")
            )
        form_layout.addRow("Prénom :", self.input_prenom)

        self.input_telephone = QLineEdit()
        self.input_telephone.setPlaceholderText(
            "Exemple : 342-80-95"
        )
        if self.is_edit_mode:
            self.input_telephone.setText(
                str(self.employee_data.get("telephone", "") or "")
            )
        form_layout.addRow("Téléphone :", self.input_telephone)

        self.input_email = QLineEdit()
        self.input_email.setPlaceholderText(
            "Exemple : employe@enoumeco.com"
        )
        if self.is_edit_mode:
            self.input_email.setText(
                str(self.employee_data.get("email", "") or "")
            )
        form_layout.addRow("Email :", self.input_email)

        self.input_numero_compte = QLineEdit()
        self.input_numero_compte.setPlaceholderText(
            "Exemple : 1234567890"
        )
        if self.is_edit_mode:
            self.input_numero_compte.setText(
                str(self.employee_data.get("numero_compte", "") or "")
            )
        form_layout.addRow("N° de Compte :", self.input_numero_compte)

        self.input_salaire_net = QLineEdit()
        self.input_salaire_net.setPlaceholderText(
            "Exemple : 250000 (en KMF)"
        )
        if self.is_edit_mode:
            salaire = self.employee_data.get("salaire_net")
            if salaire is not None:
                self.input_salaire_net.setText(str(int(salaire)))
        form_layout.addRow("Salaire net (KMF) :", self.input_salaire_net)

        self.input_service = QLineEdit()
        self.input_service.setPlaceholderText(
            "Exemple : Comptabilité, Secrétariat..."
        )
        if self.is_edit_mode:
            self.input_service.setText(
                str(self.employee_data.get("service_affecte", "") or "")
            )
        form_layout.addRow("Service affecté :", self.input_service)

        self.input_date_recrutee = QDateEdit()
        self.input_date_recrutee.setCalendarPopup(True)
        self.input_date_recrutee.setDisplayFormat("dd/MM/yyyy")
        if self.is_edit_mode and self.employee_data.get("date_recrutee"):
            date_str = str(self.employee_data["date_recrutee"])[:10]
            try:
                annee, mois, jour = date_str.split("-")
                self.input_date_recrutee.setDate(
                    QDate(int(annee), int(mois), int(jour))
                )
            except Exception:
                pass
        form_layout.addRow("Date recrutée :", self.input_date_recrutee)

        self.active_checkbox = QCheckBox("Employé actif")
        self.active_checkbox.setChecked(
            bool(self.employee_data.get("is_active", True))
        )
        form_layout.addRow("", self.active_checkbox)

        layout.addLayout(form_layout)
        layout.addStretch()

        boutons = QHBoxLayout()
        boutons.addStretch()

        btn_annuler = QPushButton("← Retour")
        btn_annuler.clicked.connect(self.back_requested.emit)
        boutons.addWidget(btn_annuler)

        btn_enregistrer = QPushButton("💾 Enregistrer")
        btn_enregistrer.clicked.connect(self.on_save)
        boutons.addWidget(btn_enregistrer)

        layout.addLayout(boutons)

    def on_save(self):
        nom = self.input_nom.text().strip()
        prenom = self.input_prenom.text().strip()

        if not nom or not prenom:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Le nom et le prénom sont obligatoires.",
            )
            return

        salaire_txt = "".join(
            ch for ch in self.input_salaire_net.text() if ch.isdigit()
        )

        payload = {
            "nom": nom,
            "prenom": prenom,
            "telephone": self.input_telephone.text().strip() or None,
            "email": self.input_email.text().strip() or None,
            "numero_compte": (
                self.input_numero_compte.text().strip() or None
            ),
            "salaire_net": float(salaire_txt) if salaire_txt else None,
            "service_affecte": self.input_service.text().strip() or None,
            "date_recrutee": (
                self.input_date_recrutee.date().toString("yyyy-MM-dd")
            ),
            "is_active": self.active_checkbox.isChecked(),
        }

        if self.is_edit_mode:
            payload["id"] = self.employee_data.get("id")

        self.save_requested.emit(payload)


# ==========================================================
# FICHE D'APERÇU ENSEIGNANT
# ==========================================================



class TeacherDetailDialog(QDialog):
    """
    Fiche d'aperçu d'un enseignant sous forme de carte.
    """



    def __init__(
        self,
        teacher_data: Dict[str, Any],
        classe_nom: str = "Non affecté",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)



        self.teacher_data = teacher_data
        self.classe_nom = classe_nom



        self.setWindowTitle(
            f"Fiche de {teacher_data.get('prenom', '')} "
            f"{teacher_data.get('nom', '')}"
        )
        self.setMinimumWidth(420)



        self.init_ui()



    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(
            20,
            20,
            20,
            20,
        )



        # --------------------------------------------------
        # Carte principale
        # --------------------------------------------------



        card = QFrame()
        card.setStyleSheet(
            """
            QFrame {
                background-color: #F8FAFC;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                padding: 15px;
            }
            """
        )



        card_layout = QVBoxLayout(card)
        card_layout.setSpacing(10)



        # Nom complet
        nom_label = QLabel(
            f"👨‍🏫 {self.teacher_data.get('prenom', '')} "
            f"{self.teacher_data.get('nom', '')}"
        )
        nom_label.setFont(
            QFont("Arial", 16, QFont.Bold)
        )
        nom_label.setStyleSheet(
            "color: #2c3e50; border: none;"
        )
        card_layout.addWidget(nom_label)



        # Matricule
        matricule_label = QLabel(
            f"Matricule : {self.teacher_data.get('matricule', 'N/A')}"
        )
        matricule_label.setStyleSheet(
            "color: #475569; border: none;"
        )
        card_layout.addWidget(matricule_label)



        # Séparateur
        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setStyleSheet(
            "color: #E2E8F0; border: none;"
        )
        card_layout.addWidget(separator)



        # Téléphone
        telephone = (
            self.teacher_data.get("telephone")
            or "Non renseigné"
        )
        tel_label = QLabel(
            f"📞 Téléphone : {telephone}"
        )
        tel_label.setStyleSheet(
            "color: #475569; border: none;"
        )
        card_layout.addWidget(tel_label)



        # Email
        email = (
            self.teacher_data.get("email")
            or "Non renseigné"
        )
        email_label = QLabel(
            f"📧 Email : {email}"
        )
        email_label.setStyleSheet(
            "color: #475569; border: none;"
        )
        card_layout.addWidget(email_label)



        # Classe affectée
        classe_label = QLabel(
            f"🏫 Classe affectée : {self.classe_nom}"
        )
        classe_label.setStyleSheet(
            "color: #475569; border: none;"
        )
        card_layout.addWidget(classe_label)



        # Matières attribuées
        matieres = (
            self.teacher_data.get("matieres")
            or "Aucune matière attribuée"
        )
        matieres_label = QLabel(
            f"📚 Matières attribuées : {matieres}"
        )
        matieres_label.setWordWrap(True)
        matieres_label.setStyleSheet(
            "color: #475569; border: none;"
        )
        card_layout.addWidget(matieres_label)



        # Diplômes
        diplomes = []
        for i in range(1, 5):
            diplome = self.teacher_data.get(
                f"diplome_{i}"
            )

            if diplome:
                diplomes.append(diplome)



        diplomes_text = (
            ", ".join(diplomes)
            if diplomes
            else "Aucun diplôme renseigné"
        )
        diplomes_label = QLabel(
            f"🎓 Diplômes : {diplomes_text}"
        )
        diplomes_label.setWordWrap(True)
        diplomes_label.setStyleSheet(
            "color: #475569; border: none;"
        )
        card_layout.addWidget(diplomes_label)



        # Statut
        statut = (
            "Actif"
            if self.teacher_data.get("is_active", True)
            else "Inactif"
        )
        statut_label = QLabel(
            f"Statut : {statut}"
        )
        statut_label.setStyleSheet(
            "color: #475569; border: none;"
        )
        card_layout.addWidget(statut_label)



        layout.addWidget(card)



        # --------------------------------------------------
        # Bouton Fermer
        # --------------------------------------------------



        close_button = QPushButton("Fermer")
        close_button.clicked.connect(
            self.accept
        )

        layout.addWidget(close_button)

# ==========================================================
# VUE PRINCIPALE DE PARAMÉTRAGE
# ==========================================================


class EcolageTab(QWidget):
    def __init__(self, settings_service, parent=None):
        super().__init__(parent)
        self.settings_service = settings_service
        self.classes = []
        self.class_checkboxes = {}
        self.class_categorie = {}
        self.editing_id = None
        self._build_ui()

    def _build_ui(self):
        from PySide6.QtWidgets import (
            QCheckBox, QComboBox, QDoubleSpinBox, QFormLayout,
            QFrame, QGroupBox, QHBoxLayout, QMessageBox,
            QPushButton, QScrollArea, QVBoxLayout,
        )

        layout = QVBoxLayout(self)
        form_frame = QGroupBox("Paramètres d'écolage")
        form = QFormLayout(form_frame)

        self.filtre_primaire = QCheckBox("Primaire")
        self.filtre_maternelle = QCheckBox("Maternelle")
        filtres = QHBoxLayout()
        filtres.addWidget(self.filtre_primaire)
        filtres.addWidget(self.filtre_maternelle)
        filtres.addStretch()
        form.addRow("Catégorie :", filtres)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setMaximumHeight(120)
        frame = QFrame()
        self.classes_layout = QVBoxLayout(frame)
        self.scroll.setWidget(frame)
        form.addRow("Classes :", self.scroll)

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["Normal", "Boursier"])
        form.addRow("Mode de paiement :", self.mode_combo)

        self.montant_input = QDoubleSpinBox()
        self.montant_input.setRange(0.0, 10000000.0)
        self.montant_input.setDecimals(0)
        self.montant_input.setSuffix(" KMF")
        form.addRow("Montant :", self.montant_input)

        boutons = QHBoxLayout()
        self.btn_save = QPushButton("💾 Enregistrer")
        self.btn_cancel = QPushButton("Annuler")
        boutons.addWidget(self.btn_save)
        boutons.addWidget(self.btn_cancel)
        boutons.addStretch()
        form.addRow("", boutons)

        self.section = SettingSection("💰 Écolage")
        self.section.set_columns(
            ["Classe", "Mode de paiement", "Montant (KMF)"]
        )
        self.section.edit_clicked.connect(self.on_edit)
        self.section.delete_clicked.connect(self.on_delete)

        layout.addWidget(form_frame)
        layout.addWidget(self.section)

        self.filtre_primaire.toggled.connect(self._filtrer)
        self.filtre_maternelle.toggled.connect(self._filtrer)
        self.btn_save.clicked.connect(self.on_save)
        self.btn_cancel.clicked.connect(self.reset_form)

    def set_classes(self, classes):
        self.classes = classes or []
        while self.classes_layout.count():
            item = self.classes_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
        self.class_checkboxes.clear()
        self.class_categorie.clear()
        for class_data in self.classes:
            if not isinstance(class_data, dict):
                continue
            cid = class_data.get("id")
            if cid is None:
                continue
            cb = QCheckBox(str(class_data.get("nom", "")))
            self.class_checkboxes[int(cid)] = cb
            self.class_categorie[int(cid)] = class_data
            self.classes_layout.addWidget(cb)
        self._filtrer()
        self.load_rules()

    def _filtrer(self):
        primaire = self.filtre_primaire.isChecked()
        maternelle = self.filtre_maternelle.isChecked()
        for cid, cb in self.class_checkboxes.items():
            data = self.class_categorie.get(cid, {})
            categorie = str(
                data.get(
                    "category_nom",
                    data.get(
                        "categorie",
                        data.get("category_name", ""),
                    ),
                ) or ""
            ).strip().lower()
            category_id = data.get("category_id")
            est_maternelle = (
                "maternelle" in categorie or category_id == 1
            )
            est_primaire = (
                "primaire" in categorie or category_id == 2
            )
            visible = True
            if primaire and not maternelle:
                visible = est_primaire
            elif maternelle and not primaire:
                visible = est_maternelle
            cb.setVisible(visible)

    def load_rules(self):
        self.section.clear_table()
        try:
            rules = self.settings_service.get_ecolage_rules()
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))
            return
        if isinstance(rules, dict):
            rules = rules.get("items", rules.get("data", []))
        if not isinstance(rules, list):
            rules = []
        classes_map = {
            cid: data.get("nom", "")
            for cid, data in self.class_categorie.items()
        }
        for rule in rules:
            if not isinstance(rule, dict):
                continue
            classe_id = rule.get("classe_id")
            self.section.add_row(
                [
                    classes_map.get(
                        classe_id,
                        rule.get("classe_nom", ""),
                    ),
                    rule.get("mode_paiement", ""),
                    f"{rule.get('montant', 0)} KMF",
                ],
                rule,
            )

    def on_save(self):
        classes_cochees = [
            cid
            for cid, cb in self.class_checkboxes.items()
            if cb.isChecked()
        ]
        if not classes_cochees:
            QMessageBox.warning(
                self, "Information", "Cochez au moins une classe."
            )
            return
        mode = self.mode_combo.currentText()
        montant = self.montant_input.value()
        try:
            if self.editing_id:
                data = {
                    "classe_id": int(classes_cochees[0]),
                    "mode_paiement": mode,
                    "montant": float(montant),
                }
                self.settings_service.update_ecolage_rule(
                    self.editing_id, data
                )
            else:
                for classe_id in classes_cochees:
                    self.settings_service.create_ecolage_rule(
                        {
                            "classe_id": int(classe_id),
                            "mode_paiement": mode,
                            "montant": float(montant),
                        }
                    )
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))
            return
        QMessageBox.information(
            self, "Succès", "Écolage enregistré avec succès."
        )
        self.reset_form()
        self.load_rules()

    def on_edit(self):
        data = self.section.get_selected_data()
        if not data:
            return
        self.editing_id = data.get("id")
        classe_id = data.get("classe_id")
        for cid, cb in self.class_checkboxes.items():
            cb.setChecked(cid == classe_id)
        index = self.mode_combo.findText(
            str(data.get("mode_paiement", "Normal"))
        )
        self.mode_combo.setCurrentIndex(
            index if index >= 0 else 0
        )
        try:
            self.montant_input.setValue(
                float(data.get("montant", 0) or 0)
            )
        except (TypeError, ValueError):
            self.montant_input.setValue(0)

    def on_delete(self):
        data = self.section.get_selected_data()
        if not data or not data.get("id"):
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez sélectionner une ligne.",
            )
            return
        reply = QMessageBox.question(
            self,
            "Confirmation",
            "Voulez-vous supprimer cette règle d'écolage ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            self.settings_service.delete_ecolage_rule(
                int(data["id"])
            )
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))
            return
        QMessageBox.information(
            self, "Succès", "Règle supprimée avec succès."
        )
        self.load_rules()

    def reset_form(self):
        self.editing_id = None
        for cb in self.class_checkboxes.values():
            cb.setChecked(False)
        self.mode_combo.setCurrentIndex(0)
        self.montant_input.setValue(0)


class SettingsView(QWidget):
    """Écran principal de paramétrage."""


    back_clicked = Signal()


    def __init__(
        self,
        api_client,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)


        self.api_client = api_client
        self.settings_service = SettingsService(api_client)


        self.class_categories: List[Dict[str, Any]] = []
        self.classes_data: List[Dict[str, Any]] = []
        self.years_data: List[Dict[str, Any]] = []
        self.subjects_data: List[Dict[str, Any]] = []
        self.evals_data: List[Dict[str, Any]] = []
        self.bulletin_data: List[Dict[str, Any]] = []


        self.init_ui()


        self.load_class_categories()
        self.load_classes()
        self.load_years()
        self.load_subjects()
        self.load_evals()
        self.load_teachers()


    # ==========================================================
    # INTERFACE
    # ==========================================================


    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)


        header_layout = QHBoxLayout()
        header_layout.setContentsMargins(20, 15, 20, 15)


        self.btn_back = QPushButton("⬅️ Retour")
        self.btn_back.clicked.connect(self.back_clicked.emit)


        title = QLabel("⚙️ Paramétrage")
        title.setFont(QFont("Arial", 18, QFont.Bold))
        title.setStyleSheet("color: #2c3e50;")


        header_layout.addWidget(self.btn_back)
        header_layout.addStretch()
        header_layout.addWidget(title)
        header_layout.addStretch()


        layout.addLayout(header_layout)


        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFixedHeight(2)
        layout.addWidget(separator)


        self.tabs = QTabWidget()


        # --------------------------------------------------
        # Classes
        # --------------------------------------------------


        # --------------------------------------------------
        # Produits Enoumeco
        # --------------------------------------------------

        self.produits_enoumeco_data = []
        self._index_ligne_total_enoumeco = None

        self.produits_enoumeco_section = SettingSection(
            "📦 Produits Enoumeco"
        )
        self.tabs.addTab(
            self._onglet_utilisateurs(),
            "Paramètre des Utilisateurs",
        )
        self.produits_enoumeco_section.set_columns([
            "Nom du produit",
            "Référence",
            "Prix d'achat (KMF)",
            "Quantité",
            "Montant Total (KMF)",
            "Type de Produit",
            "Date d'Expiration",
            "Date d'Enregistrement",
        ])

        self.produits_enoumeco_section.add_clicked.connect(
            self.ouvrir_formulaire_produits_enoumeco
        )
        self._charger_produits_enoumeco()

        # --------------------------------------------------
        # Retenu des Ponctualites
        # --------------------------------------------------

        self.retenu_ponctualites_data = []
        self._retenu_id_en_cours = None

        self.retenu_ponctualites_section = SettingSection(
            "\u23f1\ufe0f Retenu des Ponctualit\u00e9s"
        )
        self.retenu_ponctualites_section.set_columns([
            "Matricule",
            "Nom et Pr\u00e9nom",
            "Fonction",
            "Nombre d'heures",
            "Salaire de Base (KMF)",
            "Retenu par minutes/heure (KMF)",
            "Journ\u00e9e",
            "Date",
        ])
        self.retenu_ponctualites_section.add_clicked.connect(
            self.ouvrir_formulaire_retenu_ponctualites
        )
        self.retenu_ponctualites_section.edit_clicked.connect(
            self.modifier_retention_ponctualite
        )
        self.retenu_ponctualites_section.delete_clicked.connect(
            self.supprimer_retention_ponctualite
        )
        self.btn_importer_retenu_paie = QPushButton("Importer depuis Paie")
        self.btn_importer_retenu_paie.clicked.connect(
            self.importer_employes_paie_retenu
        )
        _lay_import = self.retenu_ponctualites_section.layout()
        if _lay_import is not None:
            _lay_import.addWidget(self.btn_importer_retenu_paie)
        self._charger_retentions_ponctualites()

        # Formulaire Retenu des Ponctualites
        self.retenu_ponctualites_tab = QWidget()
        layout_retenu = QVBoxLayout(self.retenu_ponctualites_tab)

        form_retenu = QFormLayout()
        self.input_matricule_retenu = QLineEdit()
        self.input_matricule_retenu.setPlaceholderText(
            "Matricule de l'employ\u00e9"
        )
        form_retenu.addRow(
            "Matricule :",
            self.input_matricule_retenu,
        )

        self.btn_valider_matricule_retenu = QPushButton(
            "Valider le matricule"
        )
        self.btn_valider_matricule_retenu.clicked.connect(
            self._valider_matricule_retenu
        )
        form_retenu.addRow(
            "",
            self.btn_valider_matricule_retenu,
        )

        self.input_nom_retenu = QLineEdit()
        self.input_nom_retenu.setReadOnly(True)
        self.input_nom_retenu.setPlaceholderText(
            "Nom et Pr\u00e9nom de l'employ\u00e9"
        )
        form_retenu.addRow(
            "Nom et Pr\u00e9nom :",
            self.input_nom_retenu,
        )

        self.input_fonction_retenu = QLineEdit()
        self.input_fonction_retenu.setReadOnly(True)
        self.input_fonction_retenu.setPlaceholderText(
            "Fonction de l'employ\u00e9"
        )
        form_retenu.addRow(
            "Fonction :",
            self.input_fonction_retenu,
        )
        self.input_salaire_base_retenu = QLineEdit()
        self.input_salaire_base_retenu.setReadOnly(True)
        self.input_salaire_base_retenu.setPlaceholderText(
            "Calcul automatique"
        )
        form_retenu.addRow(
            "Salaire de Base (KMF) :",
            self.input_salaire_base_retenu,
        )

        self.combo_heures_retenu = QComboBox()
        self.combo_heures_retenu.addItems(
            [str(i) for i in range(1, 101)]
        )
        form_retenu.addRow(
            "Nombres d'heures de Travail/Jour :",
            self.combo_heures_retenu,
        )
        self.combo_heures_retenu.currentIndexChanged.connect(
            self._calculer_retenu_ponctualite
        )

        self.input_retenu_minute_heure = QLineEdit()
        self.input_retenu_minute_heure.setReadOnly(True)
        self.input_retenu_minute_heure.setPlaceholderText(
            "Calcul automatique"
        )
        form_retenu.addRow(
            "Retenu par minutes/heure (KMF) :",
            self.input_retenu_minute_heure,
        )

        self.combo_journee_retenu = QComboBox()
        self.combo_journee_retenu.addItems(
            ["Une seule", "Double"]
        )
        form_retenu.addRow(
            "Journ?e :",
            self.combo_journee_retenu,
        )


        layout_retenu.addLayout(form_retenu)

        boutons_retenu = QHBoxLayout()
        self.btn_enregistrer_retenu = QPushButton(
            "Enregistrer"
        )
        self.btn_enregistrer_retenu.clicked.connect(
            self.enregistrer_retention_ponctualite
        )
        self.btn_modifier_retenu = QPushButton(
            "Modifier"
        )
        self.btn_modifier_retenu.clicked.connect(
            self.modifier_retention_ponctualite
        )
        boutons_retenu.addWidget(
            self.btn_enregistrer_retenu
        )
        boutons_retenu.addWidget(
            self.btn_modifier_retenu
        )
        layout_retenu.addLayout(boutons_retenu)


        self.classes_section = SettingSection("🏫 Gestion des classes")
        self.classes_section.set_columns(
            ["Nom", "Niveau", "Catégorie", "Statut"]
        )


        self.classes_section.add_clicked.connect(self.on_add_class)
        self.classes_section.edit_clicked.connect(self.on_edit_class)
        self.classes_section.delete_clicked.connect(self.on_delete_class)


        self.tabs.addTab(self.classes_section, "Classes")


        # --------------------------------------------------
        # Années scolaires
        # --------------------------------------------------


        self.years_section = SettingSection("📅 Années scolaires")
        self.years_section.set_columns(
            ["Libellé", "Début", "Fin", "Statut"]
        )


        self.years_section.add_clicked.connect(self.on_add_year)
        self.years_section.edit_clicked.connect(self.on_edit_year)
        self.years_section.delete_clicked.connect(self.on_delete_year)


        self.tabs.addTab(self.years_section, "Années scolaires")


        # --------------------------------------------------
        # Matières
        # --------------------------------------------------


        self.subjects_section = SettingSection("📚 Matières")
        self.subjects_section.set_columns(
            [
                "Nom de la matière",
                "Description",
                "Catégorie",
                "Coefficient",
                "Classe",
                "Statut",
            ]
        )


        self.subjects_section.add_clicked.connect(self.on_add_subject)
        self.subjects_section.edit_clicked.connect(self.on_edit_subject)
        self.subjects_section.delete_clicked.connect(self.on_delete_subject)


        self.tabs.addTab(self.subjects_section, "Matières")


        # --------------------------------------------------
        # Évaluations
        # --------------------------------------------------


        self.evals_section = SettingSection("📝 Règles d'évaluation")
        self.evals_section.set_columns(
            [
                "Classe",
                "Catégorie",
                "Note ou code",
                "Appréciation",
                "Statut",
            ]
        )


        self.evals_section.add_clicked.connect(self.on_add_eval)
        self.evals_section.edit_clicked.connect(self.on_edit_eval)
        self.evals_section.delete_clicked.connect(self.on_delete_eval)

        self.btn_select_all_evals = QPushButton(
            "Sélectionner tout"
        )
        self.btn_select_all_evals.clicked.connect(
            self.on_select_all_evals
        )
        header_layout_evals = self.evals_section.layout().itemAt(0)
        if header_layout_evals is not None:
            header_layout_evals.addWidget(self.btn_select_all_evals)


        self.tabs.addTab(self.evals_section, "Évaluations")

        self.ecolage_tab = EcolageTab(
            settings_service=self.settings_service
        )
        self.tabs.addTab(self.ecolage_tab, "💰 Écolage")
                # --------------------------------------------------
        # Enseignants
        # --------------------------------------------------



        self.teachers_section = SettingSection("👨‍🏫 Enseignants")
        self.teachers_section.set_columns(
            [
                "Matricule",
                "Nom",
                "Prénom",
                "N° de Compte",
                "Salaire Net",
                "Classe affectée",
                "Matières attribués",
            ]
        )
         
        refresh_layout = QHBoxLayout()
        refresh_layout.addStretch()

        self.btn_refresh_teachers = QPushButton("🔄 Actualiser")
        self.btn_refresh_teachers.clicked.connect(
            self.load_teachers
        )

        refresh_layout.addWidget(self.btn_refresh_teachers)

        self.teachers_section.layout().insertLayout(
            1,
            refresh_layout,
        )


        self.teachers_section.add_clicked.connect(self.on_add_teacher)
        self.teachers_section.edit_clicked.connect(self.on_edit_teacher)
        self.teachers_section.delete_clicked.connect(self.on_delete_teacher)

        search_layout = QHBoxLayout()

        self.teacher_search_input = QLineEdit()
        self.teacher_search_input.setPlaceholderText(
            "Rechercher par matricule, nom ou prénom..."
        )

        self.teacher_search_input.textChanged.connect(
            self.load_teachers
        )

        search_layout.addWidget(self.teacher_search_input)

        self.teachers_section.layout().insertLayout(
            1,
            search_layout,
        )
        
        self.teachers_section.table.itemDoubleClicked.connect(
            self.on_teacher_double_click
        )
        self.tabs.addTab(self.teachers_section, "Enseignant")

        # --------------------------------------------------
        # Employés Enoumeco
        # --------------------------------------------------
        self.employees_section = SettingSection("👔 Employés Enoumeco")
        self.employees_section.set_columns(
            [
                "Matricule",
                "Nom",
                "Prénom",
                "N° de Compte",
                "Salaire Net",
                "Service affecté",
                "Date recrutée",
            ]
        )

        self.employees_section.add_clicked.connect(self.on_add_employee)
        self.employees_section.edit_clicked.connect(self.on_edit_employee)
        self.employees_section.delete_clicked.connect(self.on_delete_employee)

        self.employee_search_input = QLineEdit()
        self.employee_search_input.setPlaceholderText(
            "Rechercher par matricule, nom ou prénom..."
        )
        self.employee_search_input.textChanged.connect(
            self.load_employees
        )
        self.employees_section.layout().insertLayout(
            1,
            self._hbox_recherche_employee(),
        )

        self.tabs.addTab(self.employees_section, "Employé Enoumeco")

        # Charger automatiquement les employes a l'ouverture du module
        self.load_employees()

        # --------------------------------------------------
        # ONGLET PRODUIT
        # --------------------------------------------------
        self.produit_tab = ProduitTab(
            api_client=getattr(self, "api_client", None)
        )
        self.tabs.addTab(self.produit_tab, "Produit")

        self.tabs.addTab(
            self.produits_enoumeco_section,
            "Produits Enoumeco"
        )
        self.tabs.addTab(
            self.retenu_ponctualites_section,
            "Retenu des Ponctualit\u00e9s"
        )

        # --------------------------------------------------
        # Horaires de Travail
        # --------------------------------------------------
        self.horaires_tab = (
            self._creer_onglet_horaires()
        )
        self.tabs.addTab(
            self.horaires_tab,
            "Horaires de Travail"
        )


        # Onglet Produits Enoumeco
        self.produits_enoumeco_tab = QWidget()
        layout_enoumeco = QVBoxLayout(self.produits_enoumeco_tab)

        form_enoumeco = QFormLayout()
        self.input_nom_enoumeco = QLineEdit()
        self.input_nom_enoumeco.setPlaceholderText("Nom du produit")
        form_enoumeco.addRow("Nom du produit :", self.input_nom_enoumeco)

        self.combo_type_produit_enoumeco = QComboBox()
        self.combo_type_produit_enoumeco.addItems([
            "Informatique",
            "Ménagère",
            "Scolaire",
            "Mécanique",
            "Auto",
            "Électricité",
            "Plomberie",
            "Autre",
        ])
        form_enoumeco.addRow("Type de Produit :", self.combo_type_produit_enoumeco)

        self.input_reference_enoumeco = QLineEdit()
        self.input_reference_enoumeco.setPlaceholderText("Référence")
        form_enoumeco.addRow("Référence :", self.input_reference_enoumeco)

        self.input_prix_achat_enoumeco = QLineEdit()
        self.input_prix_achat_enoumeco.setPlaceholderText("Exemple : 5000 (KMF)")
        form_enoumeco.addRow("Prix d'achat (KMF) :", self.input_prix_achat_enoumeco)

        self.spin_quantite_enoumeco = QSpinBox()
        self.spin_quantite_enoumeco.setRange(0, 1000000)
        form_enoumeco.addRow("Quantité :", self.spin_quantite_enoumeco)

        self.input_montant_total_enoumeco = QLineEdit()
        self.input_montant_total_enoumeco.setReadOnly(True)
        self.input_montant_total_enoumeco.setPlaceholderText("Calcul automatique")
        form_enoumeco.addRow("Montant Total (KMF) :", self.input_montant_total_enoumeco)

        self.input_prix_achat_enoumeco.textChanged.connect(
            self._calculer_montant_enoumeco
        )
        self.spin_quantite_enoumeco.valueChanged.connect(
            self._calculer_montant_enoumeco
        )

        self.date_expiration_enoumeco = QDateEdit()
        self.date_expiration_enoumeco.setCalendarPopup(True)
        form_enoumeco.addRow("Date d'Expiration :", self.date_expiration_enoumeco)

        self.date_enregistrement_enoumeco = QDateEdit()
        self.date_enregistrement_enoumeco.setCalendarPopup(True)
        self.date_enregistrement_enoumeco.setDate(QDate.currentDate())
        form_enoumeco.addRow("Date d'Enregistrement :", self.date_enregistrement_enoumeco)

        layout_enoumeco.addLayout(form_enoumeco)

        boutons_enoumeco = QHBoxLayout()
        btn_enregistrer_enoumeco = QPushButton("Enregistrer le produit")
        btn_enregistrer_enoumeco.clicked.connect(
            self.enregistrer_produit_enoumeco
        )
        boutons_enoumeco.addWidget(btn_enregistrer_enoumeco)
        layout_enoumeco.addLayout(boutons_enoumeco)

        # --------------------------------------------------
        # Paramétrage Bulletins (Primaire)
        # --------------------------------------------------

        self.bulletin_section = SettingSection("📊 Paramétrage Bulletins (Primaire)")
        self.bulletin_section.set_columns(
            [
                "Matière",
                "Description",
                "Compétence (10/7/5)",
                "Maîtrise (8/6/0)",
                "Niveau",
            ]
        )

        self.bulletin_section.add_clicked.connect(self.on_add_bulletin_setting)
        self.bulletin_section.edit_clicked.connect(self.on_edit_bulletin_setting)



        self.stack = QStackedWidget()
        self.stack.addWidget(self.tabs)


        layout.addWidget(self.stack)


    # ==========================================================
    # NAVIGATION
    # ==========================================================

    def go_back(self):
        if self.stack.indexOf(self.tabs) != -1:
            self.stack.setCurrentWidget(self.tabs)


    def show_form(self, form: QWidget):
        if self.stack.indexOf(form) == -1:
            self.stack.addWidget(form)
        self.stack.setCurrentWidget(form)

    # ==========================================================
    # CATÉGORIES
    # ==========================================================


    def load_class_categories(self):
        try:
            self.class_categories = self.settings_service.get_class_categories()
        except Exception as error:
            self.class_categories = []
            QMessageBox.warning(
                self,
                "Catégories",
                "Impossible de charger les catégories de classes.\n\n" + str(error),
            )


    # ==========================================================
    # CLASSES
    # ==========================================================


    def load_classes(self):
        self.classes_section.clear_table()
        self.classes_data = []


        try:
            self.classes_data = (
                self.settings_service.get_classes_settings()
            )
            self.ecolage_tab.set_classes(self.classes_data)


            for class_item in self.classes_data:
                category_name = (
                    class_item.get("category_nom")
                    or class_item.get("category_name")
                    or str(class_item.get("category_id", "N/A"))
                )


                if category_name.isdigit():
                    cat_id = int(category_name)
                    if cat_id == 1:
                        category_name = "Maternelle"
                    elif cat_id == 2:
                        category_name = "Primaire"
                    elif cat_id == 3:
                        category_name = "Collège"


                niveau = class_item.get("niveau") or class_item.get("level") or ""


                active = bool(class_item.get("is_active", True))


                self.classes_section.add_row(
                    [
                        class_item.get("nom", ""),
                        niveau,
                        category_name,
                        "Active" if active else "Inactive",
                    ],
                    row_data=class_item,
                )


        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger les classes.\n\n" + str(error),
            )


    def _calculer_montant_enoumeco(self):
        try:
            prix = float(self.input_prix_achat_enoumeco.text() or 0)
        except ValueError:
            prix = 0.0

        quantite = self.spin_quantite_enoumeco.value()
        montant = prix * quantite
        self.input_montant_total_enoumeco.setText(f"{montant:g}")

    def ouvrir_formulaire_produits_enoumeco(self):
        if not hasattr(self, "_dialog_enoumeco") or self._dialog_enoumeco is None:
            self._dialog_enoumeco = QDialog(self)
            self._dialog_enoumeco.setWindowTitle("Produits Enoumeco")
            self._dialog_enoumeco.setMinimumWidth(520)

            layout_dialog = QVBoxLayout(self._dialog_enoumeco)
            layout_dialog.addWidget(self.produits_enoumeco_tab)

        self._dialog_enoumeco.exec()

    def _charger_produits_enoumeco(self):
        try:
            donnees = self.api_client.request(
                "GET",
                "/api/produits-enoumeco",
                authenticated=True,
            )
        except Exception as error:
            print(
                "Chargement produits impossible :",
                error,
            )
            return
        self.produits_enoumeco_data = []
        section = self.produits_enoumeco_section
        section.clear_table()
        self._index_ligne_total_enoumeco = None
        for p in donnees if isinstance(donnees, list) else []:
            ligne = [
                str(p.get("nom") or ""),
                str(p.get("reference") or ""),
                str(p.get("prix_achat") or ""),
                str(p.get("quantite") or ""),
                str(p.get("montant_total") or ""),
                str(p.get("type_produit") or ""),
                str(p.get("date_expiration") or ""),
                str(p.get("date_enregistrement") or ""),
            ]
            self.produits_enoumeco_data.append(ligne)
            section.add_row(ligne)
        self._maj_total_produits_enoumeco()

    def _maj_total_produits_enoumeco(self):
        total = 0.0
        for donnees in self.produits_enoumeco_data:
            try:
                total += float(donnees[4])
            except (ValueError, TypeError):
                pass
        if total == int(total):
            texte = f"{int(total)}"
        else:
            texte = f"{total:.2f}"
        section = self.produits_enoumeco_section
        if self._index_ligne_total_enoumeco is not None:
            idx = self._index_ligne_total_enoumeco
            if 0 <= idx < section.table.rowCount():
                section.table.removeRow(idx)
        section.add_row(
            [
                "TOTAL",
                "",
                "",
                "",
                texte,
                "",
                "",
                "",
            ]
        )
        self._index_ligne_total_enoumeco = (
            section.table.rowCount() - 1
        )


    def _creer_onglet_horaires(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(
            20, 20, 20, 20
        )
        layout.setSpacing(15)

        titre = QLabel(
            "Horaires de Travail"
        )
        titre.setStyleSheet(
            "font-size: 18px;"
            " font-weight: bold;"
        )
        layout.addWidget(titre)

        titre_matin = QLabel(
            "Jours Ouvrables Matin"
        )
        titre_matin.setStyleSheet(
            "font-weight: bold;"
        )
        layout.addWidget(titre_matin)

        self.table_horaires_matin = (
            QTableWidget(5, 3)
        )
        self.table_horaires_matin.setHorizontalHeaderLabels(
            [
                "Jours Ouvrables Matin",
                "Heure Entree",
                "Heure Sortie",
            ]
        )
        jours = [
            "Lundi", "Mardi", "Mercredi",
            "Jeudi", "Vendredi",
        ]
        for i, j in enumerate(jours):
            item = QTableWidgetItem(j)
            item.setFlags(
                item.flags()
                & ~Qt.ItemIsEditable
            )
            self.table_horaires_matin.setItem(
                i, 0, item
            )
            item.setTextAlignment(
                Qt.AlignCenter
            )
        self.table_horaires_matin.horizontalHeader(
        ).setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(
            self.table_horaires_matin
        )

        titre_apres = QLabel(
            "Jours Ouvrables Apres-midi"
        )
        titre_apres.setStyleSheet(
            "font-weight: bold;"
        )
        layout.addWidget(titre_apres)

        self.table_horaires_apres = (
            QTableWidget(5, 3)
        )
        self.table_horaires_apres.setHorizontalHeaderLabels(
            [
                "Jours Ouvrables Apres-midi",
                "Heure Entree",
                "Heure Sortie",
            ]
        )
        for i, j in enumerate(jours):
            item = QTableWidgetItem(j)
            item.setFlags(
                item.flags()
                & ~Qt.ItemIsEditable
            )
            self.table_horaires_apres.setItem(
                i, 0, item
            )
            item.setTextAlignment(
                Qt.AlignCenter
            )
        self.table_horaires_apres.horizontalHeader(
        ).setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(
            self.table_horaires_apres
        )

        btn_layout = QHBoxLayout()
        self.btn_enregistrer_horaires = (
            QPushButton("Enregistrer")
        )
        self.btn_enregistrer_horaires.clicked.connect(
            self.enregistrer_horaires
        )
        self.btn_modifier_horaires = (
            QPushButton("Modifier")
        )
        self.btn_modifier_horaires.clicked.connect(
            self.charger_horaires
        )
        self.btn_supprimer_horaires = (
            QPushButton("Supprimer")
        )
        self.btn_supprimer_horaires.clicked.connect(
            self.supprimer_horaires
        )
        btn_layout.addWidget(
            self.btn_enregistrer_horaires
        )
        btn_layout.addWidget(
            self.btn_modifier_horaires
        )
        btn_layout.addWidget(
            self.btn_supprimer_horaires
        )
        layout.addLayout(btn_layout)

        self.charger_horaires()
        return widget

    def enregistrer_horaires(self):
        horaires = []
        for periode, table in (
            (
                "matin",
                self.table_horaires_matin,
            ),
            (
                "apres_midi",
                self.table_horaires_apres,
            ),
        ):
            for row in range(5):
                jour_item = (
                    table.item(row, 0)
                )
                entree = (
                    table.item(row, 1)
                )
                sortie = (
                    table.item(row, 2)
                )
                e = (
                    entree.text().strip()
                    if entree
                    else ""
                )
                s = (
                    sortie.text().strip()
                    if sortie
                    else ""
                )
                for valeur in (e, s):
                    if valeur and (
                        len(valeur) != 5
                        or valeur[2] != ":"
                    ):
                        QMessageBox.warning(
                            self,
                            "Format invalide",
                            "Veuillez saisir les"
                            " heures au format"
                            " HH:MM.",
                        )
                        return
                horaires.append(
                    {
                        "jour": (
                            jour_item.text()
                            if jour_item
                            else ""
                        ),
                        "heure_entree": e,
                        "heure_sortie": s,
                        "periode": periode,
                    }
                )
        try:
            self.api_client.request(
                "POST",
                "/api/horaires-travail",
                json={
                    "horaires": horaires
                },
                authenticated=True,
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Enregistrement",
                str(error),
            )
            return
        QMessageBox.information(
            self,
            "Succes",
            "Horaires enregistres.",
        )
        self.charger_horaires()

    def _item_horaires(
        self, table, row, col,
        texte="",
    ):
        item = table.item(row, col)
        if item is None:
            item = QTableWidgetItem(
                texte
            )
            table.setItem(
                row, col, item
            )
        else:
            item.setText(texte)
        item.setTextAlignment(
            Qt.AlignCenter
        )
        return item

    def charger_horaires(self):
        try:
            data = (
                self.api_client.request(
                    "GET",
                    "/api/horaires-travail",
                    authenticated=True,
                )
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Chargement",
                str(error),
            )
            return
        if not isinstance(
            data, list
        ):
            return
        for h in data:
            periode = (
                h.get("periode")
                or "matin"
            )
            table = (
                self.table_horaires_matin
                if periode == "matin"
                else (
                    self.table_horaires_apres
                )
            )
            jours_map = {
                "Lundi": 0,
                "Mardi": 1,
                "Mercredi": 2,
                "Jeudi": 3,
                "Vendredi": 4,
            }
            jour = str(
                h.get("jour", "")
            ).strip()
            row = jours_map.get(
                jour, -1
            )
            if row < 0:
                continue
            self._item_horaires(
                table,
                row,
                1,
                str(
                    h.get(
                        "heure_entree",
                        "",
                    )
                    or ""
                ),
            )
            self._item_horaires(
                table,
                row,
                2,
                str(
                    h.get(
                        "heure_sortie",
                        "",
                    )
                    or ""
                ),
            )
        for row in range(
            self.
            table_horaires_apres
            .rowCount()
        ):
            for col in range(
                self.
                table_horaires_apres
                .columnCount()
            ):
                item = (
                    self.
                    table_horaires_apres
                    .item(row, col)
                )
                if item:
                    item.setTextAlignment(
                        Qt.AlignCenter
                    )

    def supprimer_horaires(self):
        row = (
            self.table_horaires_matin.currentRow()
        )
        table = (
            self.table_horaires_matin
        )
        if row < 0:
            row = (
                self.table_horaires_apres.currentRow()
            )
            table = (
                self.table_horaires_apres
            )
        if row < 0:
            QMessageBox.warning(
                self,
                "Selection requise",
                "Veuillez selectionner"
                " une ligne.",
            )
            return
        table.item(
            row, 1
        ).setText("")
        table.item(
            row, 2
        ).setText("")
        self.enregistrer_horaires()

    def ouvrir_formulaire_retenu_ponctualites(self):
        if (
            not hasattr(self, "_dialog_retenu")
            or self._dialog_retenu is None
        ):
            self._dialog_retenu = QDialog(self)
            self._dialog_retenu.setWindowTitle(
                "Retenu des Ponctualit\u00e9s"
            )
            self._dialog_retenu.setMinimumWidth(520)
            layout_dialog = QVBoxLayout(
                self._dialog_retenu
            )
            layout_dialog.addWidget(
                self.retenu_ponctualites_tab
            )
        self._dialog_retenu.exec()

    def _valider_matricule_retenu(self):
        matricule = (
            self.input_matricule_retenu
            .text()
            .strip()
        )
        if not matricule:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Veuillez saisir le matricule.",
            )
            return
        try:
            employes = (
                self.api_client.request(
                    "GET",
                    "/api/payroll",
                    authenticated=True,
                )
                or []
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Paie",
                "Impossible de r\u00e9cup\u00e9rer "
                "les employ\u00e9s.\n\n"
                + str(error),
            )
            return
        fiche = None
        for e in reversed(employes):
            if str(
                e.get("matricule", "")
            ) == matricule:
                fiche = e
                break
        if not fiche:
            self.input_nom_retenu.clear()
            self.input_fonction_retenu.clear()
            QMessageBox.warning(
                self,
                "Employ\u00e9 introuvable",
                "Aucun employ\u00e9 ne correspond "
                "au matricule saisi.",
            )
            return
        nom = str(fiche.get("nom") or "")
        prenom = str(
            fiche.get("prenom") or ""
        )
        self.input_nom_retenu.setText(
            (nom + " " + prenom).strip()
        )
        self.input_fonction_retenu.setText(
            str(fiche.get("fonction") or "")
        )
        self.input_salaire_base_retenu.setText(
            str(fiche.get("salaire_base") or "")
        )
        self._calculer_retenu_ponctualite()

    def _charger_retentions_ponctualites(self):
        try:
            donnees = (
                self.api_client.request(
                    "GET",
                    "/api/retentions-ponctualites",
                    authenticated=True,
                )
            )
        except Exception as error:
            print(
                "Chargement retenues impossible :",
                error,
            )
            return
        self.retenu_ponctualites_data = []
        section = (
            self.retenu_ponctualites_section
        )
        section.clear_table()
        for r in (
            donnees
            if isinstance(donnees, list)
            else []
        ):
            try:
                salaire_base = float(r.get("salaire_base") or 0)
                nombre_heures = float(
                    r.get("nombre_heures") or 0
                )
            except (TypeError, ValueError):
                salaire_base = 0.0
                nombre_heures = 0.0
            if nombre_heures > 0:
                retenu_affiche = (
                    salaire_base
                    / (nombre_heures * 60 * 20)
                )
                retenu_affiche = f"{retenu_affiche:.2f}"
            else:
                retenu_affiche = str(
                    r.get("retenu_minute_heure") or ""
                )
            ligne = [
                str(r.get("matricule") or ""),
                str(r.get("nom_prenom") or ""),
                str(r.get("fonction") or ""),
                str(r.get("nombre_heures") or ""),
                str(r.get("salaire_base") or ""),
                retenu_affiche,
                str(
                    r.get("journee")
                    or "Une seule"
                ),
                str(r.get("date") or ""),
            ]
            self.retenu_ponctualites_data.append(
                ligne
            )
            section.add_row(ligne, r)

    def importer_employes_paie_retenu(self):
        try:
            fiches = self.api_client.request(
                "GET", "/api/payroll", authenticated=True
            ) or []
            existantes = self.api_client.request(
                "GET", "/api/retentions-ponctualites", authenticated=True
            ) or []
        except Exception as error:
            QMessageBox.warning(
                self, "Paie",
                "Impossible de r\u00e9cup\u00e9rer les donn\u00e9es.\n\n" + str(error),
            )
            return
        deja = {str(r.get("matricule") or "").strip() for r in existantes}
        derniere = {}
        for fiche in fiches:
            mat = str(fiche.get("matricule") or "").strip()
            if mat:
                derniere[mat] = fiche
        a_importer = [(m, fi) for m, fi in derniere.items() if m not in deja]
        if not a_importer:
            QMessageBox.information(
                self, "Import",
                "Aucun nouvel employ\u00e9 \u00e0 importer.",
            )
            return
        reponse = QMessageBox.question(
            self, "Importer depuis Paie",
            "Importer " + str(len(a_importer))
            + " employ\u00e9(s) depuis l'\u00e9tat salarial ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return
        importes = 0
        for mat, fiche in a_importer:
            nom = str(fiche.get("nom") or "").strip()
            prenom = str(fiche.get("prenom") or "").strip()
            payload = {
                "matricule": mat,
                "nom_prenom": (nom + " " + prenom).strip(),
                "fonction": str(fiche.get("fonction") or "").strip(),
                "salaire_base": float(fiche.get("salaire_base") or 0),
            }
            try:
                self.api_client.request(
                    "POST", "/api/retentions-ponctualites",
                    json=payload, authenticated=True,
                )
            except Exception as error:
                self._charger_retentions_ponctualites()
                QMessageBox.warning(
                    self, "Import interrompu",
                    str(importes) + " employ\u00e9(s) import\u00e9(s) avant l'erreur sur "
                    + mat + ".\n\n" + str(error),
                )
                return
            importes += 1
        self._charger_retentions_ponctualites()
        QMessageBox.information(
            self, "Import termin\u00e9",
            str(importes) + " employ\u00e9(s) import\u00e9(s) depuis Paie.",
        )

    def supprimer_retention_ponctualite(self):
        donnees = (
            self.retenu_ponctualites_section
            .get_selected_data()
        )
        if not donnees:
            QMessageBox.warning(
                self,
                "S\u00e9lection requise",
                "Veuillez s\u00e9lectionner une retenue dans le tableau.",
            )
            return
        reponse = QMessageBox.question(
            self,
            "Confirmation",
            "Voulez-vous vraiment supprimer cette retenue ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return
        try:
            self.api_client.request(
                "DELETE",
                "/api/retentions-ponctualites/"
                + str(donnees.get("id")),
                authenticated=True,
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Suppression",
                "Impossible de supprimer la retenue.\n\n"
                + str(error),
            )
            return
        self._charger_retentions_ponctualites()
        QMessageBox.information(
            self,
            "Retenue supprime\u00e9e",
            "La retenue a \u00e9t\u00e9 supprim\u00e9e.",
        )

    def _calculer_retenu_ponctualite(self):
        try:
            salaire = float(
                self.input_salaire_base_retenu
                .text()
                .strip()
                or 0
            )
            heures = float(
                self.combo_heures_retenu
                .currentText()
                or 0
            )
        except ValueError:
            salaire = 0.0
            heures = 0.0
        if heures > 0:
            retenu = (
                (salaire / heures)
                / 60
                / 20
            )
            self.input_retenu_minute_heure.setText(
                f"{retenu:.2f}"
            )
        else:
            self.input_retenu_minute_heure.clear()

    def enregistrer_retention_ponctualite(self):
        matricule = (
            self.input_matricule_retenu
            .text()
            .strip()
        )
        if not matricule:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Veuillez saisir le matricule.",
            )
            return
        if not self.input_nom_retenu.text().strip():
            QMessageBox.warning(
                self,
                "Validation requise",
                "Veuillez valider le matricule.",
            )
            return
        payload = {
            "matricule": matricule,
            "nom_prenom": (
                self.input_nom_retenu
                .text()
                .strip()
            ),
            "fonction": (
                self.input_fonction_retenu
                .text()
                .strip()
            ),
            "nombre_heures": (
                self.combo_heures_retenu
                .currentText()
            ),
            "salaire_base": float(
                self.input_salaire_base_retenu
                .text()
                .strip()
                or 0
            ),
            "retenu_minute_heure": float(
                self.input_retenu_minute_heure
                .text()
                .strip()
                or 0
            ),
            "journee": (
                self.combo_journee_retenu
                .currentText()
            ),
        }
        try:
            if self._retenu_id_en_cours:
                self.api_client.request(
                    "PUT",
                    "/api/retentions-ponctualites/"
                    + str(
                        self._retenu_id_en_cours
                    ),
                    json=payload,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "POST",
                    "/api/retentions-ponctualites",
                    json=payload,
                    authenticated=True,
                )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Enregistrement",
                "Impossible de sauvegarder "
                "la retenue.\n\n"
                + str(error),
            )
            return
        self._charger_retentions_ponctualites()
        self.input_matricule_retenu.clear()
        self.input_nom_retenu.clear()
        self.input_fonction_retenu.clear()
        self.combo_heures_retenu.setCurrentIndex(0)
        self.combo_journee_retenu.setCurrentIndex(0)
        self.input_retenu_minute_heure.clear()
        self.input_salaire_base_retenu.clear()
        self._retenu_id_en_cours = None
        if (
            hasattr(self, "_dialog_retenu")
            and self._dialog_retenu is not None
        ):
            self._dialog_retenu.accept()
        self.tabs.setCurrentWidget(
            self.retenu_ponctualites_section
        )
        QMessageBox.information(
            self,
            "Retenue enregistr\u00e9e",
            "La retenue a \u00e9t\u00e9 ajout\u00e9e.",
        )

    def modifier_retention_ponctualite(self):
        donnees = (
            self.retenu_ponctualites_section
            .get_selected_data()
        )
        if not donnees:
            QMessageBox.warning(
                self,
                "S\u00e9lection requise",
                "Veuillez s\u00e9lectionner une "
                "retenue dans le tableau.",
            )
            return
        self._retenu_id_en_cours = donnees.get(
            "id"
        )
        self.input_matricule_retenu.setText(
            str(donnees.get("matricule") or "")
        )
        self.input_nom_retenu.setText(
            str(donnees.get("nom_prenom") or "")
        )
        self.input_fonction_retenu.setText(
            str(donnees.get("fonction") or "")
        )
        index = (
            self.combo_heures_retenu.findText(
                str(
                    donnees.get("nombre_heures")
                    or ""
                )
            )
        )
        if index >= 0:
            self.combo_heures_retenu.setCurrentIndex(
                index
            )
        self.input_salaire_base_retenu.setText(
            str(
                donnees.get("salaire_base")
                or ""
            )
        )
        self.input_retenu_minute_heure.setText(
            str(
                donnees.get(
                    "retenu_minute_heure"
                )
                or ""
            )
        )
        index_j = (
            self.combo_journee_retenu
            .findText(
                str(
                    donnees.get(
                        "journee"
                    )
                    or "Une seule"
                )
            )
        )
        if index_j >= 0:
            self.combo_journee_retenu.setCurrentIndex(
                index_j
            )
        self._calculer_retenu_ponctualite()
        self.ouvrir_formulaire_retenu_ponctualites()

    def enregistrer_produit_enoumeco(self):
        nom = self.input_nom_enoumeco.text().strip()
        if not nom:
            QMessageBox.warning(
                self,
                "Champ requis",
                "Veuillez saisir le nom du produit."
            )
            return

        donnees = [
            nom,
            self.input_reference_enoumeco.text().strip(),
            self.input_prix_achat_enoumeco.text().strip() or "0",
            str(self.spin_quantite_enoumeco.value()),
            self.input_montant_total_enoumeco.text().strip() or "0",
            self.combo_type_produit_enoumeco.currentText(),
            self.date_expiration_enoumeco.date().toString("yyyy-MM-dd"),
            self.date_enregistrement_enoumeco.date().toString("yyyy-MM-dd"),
        ]

        payload = {
            "nom": nom,
            "reference": donnees[1],
            "prix_achat": float(donnees[2] or 0),
            "quantite": int(donnees[3] or 0),
            "montant_total": float(donnees[4] or 0),
            "type_produit": donnees[5],
            "date_expiration": donnees[6],
            "date_enregistrement": donnees[7],
        }
        try:
            self.api_client.request(
                "POST",
                "/api/produits-enoumeco",
                json=payload,
                authenticated=True,
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Enregistrement",
                "Impossible de sauvegarder le produit.\n\n" + str(error),
            )
            return
        self._charger_produits_enoumeco()

        self.input_nom_enoumeco.clear()
        self.input_reference_enoumeco.clear()
        self.input_prix_achat_enoumeco.clear()
        self.spin_quantite_enoumeco.setValue(0)
        self.input_montant_total_enoumeco.clear()
        self.combo_type_produit_enoumeco.setCurrentIndex(0)
        self.date_enregistrement_enoumeco.setDate(QDate.currentDate())
        if hasattr(self, "_dialog_enoumeco") and self._dialog_enoumeco is not None:
            self._dialog_enoumeco.accept()

        self.tabs.setCurrentWidget(self.produits_enoumeco_section)

        QMessageBox.information(
            self,
            "Produit enregistré",
            f"Le produit « {nom} » a été ajouté."
        )

    def on_add_class(self):
        self.load_class_categories()


        form = ClassForm(
            self.api_client,
            categories=self.class_categories,
            parent=self,
        )


        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_class_save)


        self.show_form(form)


    def on_class_save(self, data: Dict[str, Any]):
        payload = dict(data)
        class_id = payload.pop("id", None)


        try:
            if class_id is None:
                self.settings_service.create_class(payload)
            else:
                self.settings_service.update_class(int(class_id), payload)


            QMessageBox.information(self, "Succès", "Classe enregistrée avec succès.")


            self.go_back()
            self.load_classes()


        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


    def on_edit_class(self):
        self.load_class_categories()


        class_data = self.classes_section.get_selected_data()


        if not class_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner une classe."
            )
            return


        form = ClassForm(
            self.api_client,
            class_data=class_data,
            categories=self.class_categories,
            parent=self,
        )


        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_class_save)


        self.show_form(form)


    def on_delete_class(self):
        class_data = self.classes_section.get_selected_data()


        if not class_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner une classe."
            )
            return


        class_id = class_data.get("id")
        class_name = class_data.get("nom", "")


        if not class_id:
            QMessageBox.warning(
                self, "Erreur", "Identifiant de classe introuvable."
            )
            return


        reply = QMessageBox.question(
            self,
            "Confirmation",
            f"Voulez-vous supprimer la classe « {class_name} » ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )


        if reply != QMessageBox.Yes:
            return


        try:
            self.settings_service.delete_class(int(class_id))


            QMessageBox.information(self, "Succès", "Classe supprimée avec succès.")


            self.load_classes()


        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


    # ==========================================================
    # ANNÉES SCOLAIRES
    # ==========================================================


    def load_years(self):
        self.years_section.clear_table()
        self.years_data = []


        try:
            self.years_data = self.settings_service.get_school_years_settings()


            for year in self.years_data:
                active = bool(year.get("is_active", True))


                self.years_section.add_row(
                    [
                        year.get("libelle", year.get("label", "")),
                        SettingsView.format_date(
                            year.get("date_debut", year.get("start_date", ""))
                        ),
                        SettingsView.format_date(
                            year.get("date_fin", year.get("end_date", ""))
                        ),
                        "Active" if active else "Inactive",
                    ],
                    row_data=year,
                )


        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger les années scolaires.\n\n" + str(error),
            )


    def on_add_year(self):
        form = SchoolYearForm(self.api_client, parent=self)


        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_year_save)


        self.show_form(form)


    def on_edit_year(self):
        year_data = self.years_section.get_selected_data()


        if not year_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner une année."
            )
            return


        form = SchoolYearForm(
            self.api_client,
            year_data=year_data,
            parent=self,
        )


        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_year_save)


        self.show_form(form)


    def on_year_save(self, data: Dict[str, Any]):
        payload = dict(data)
        year_id = payload.pop("id", None)


        try:
            if year_id is None:
                self.settings_service.create_school_year(payload)
            else:
                self.settings_service.update_school_year(int(year_id), payload)


            QMessageBox.information(self, "Succès", "Année scolaire enregistrée.")


            self.go_back()
            self.load_years()


        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


    def on_delete_year(self):
        year_data = self.years_section.get_selected_data()


        if not year_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner une année."
            )
            return


        year_id = year_data.get("id")


        if not year_id:
            QMessageBox.warning(
                self, "Erreur", "Identifiant de l'année introuvable."
            )
            return


        reply = QMessageBox.question(
            self,
            "Confirmation",
            "Voulez-vous supprimer cette année ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )


        if reply != QMessageBox.Yes:
            return


        try:
            self.settings_service.delete_school_year(int(year_id))


            QMessageBox.information(self, "Succès", "Année scolaire supprimée.")


            self.load_years()


        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    # ==========================================================
    # ENSEIGNANTS
    # ==========================================================

    def load_teachers(self):
        self.teachers_section.clear_table()
        self.teachers_data = []



        try:
            search_value = self.teacher_search_input.text().strip()



            params = {}

            if search_value:
                params["search"] = search_value



            data = self.api_client.request(
                "GET",
                "/api/teachers",
                params=params,
                authenticated=True,
            )



            if isinstance(data, list):
                self.teachers_data = data

                def _cle_matricule(t):
                    m = str(
                        t.get("matricule") or ""
                    )
                    nums = re.findall(
                        r"\d+", m
                    )
                    return (
                        re.sub(
                            r"\d+", "", m
                        ),
                        int(nums[-1])
                        if nums
                        else 0,
                    )

                data.sort(
                    key=_cle_matricule
                )

                for teacher in data:
                    classes_ids = teacher.get("classes_ids") or (
                        [teacher.get("classe_id")]
                        if teacher.get("classe_id")
                        else []
                    )
                    noms_classes = []
                    for classe in self.classes_data:
                        if classe.get("id") in classes_ids:
                            noms_classes.append(
                                str(classe.get("nom") or "")
                            )
                    classe_nom = (
                        ", ".join(
                            n for n in noms_classes if n
                        )
                        if noms_classes
                        else "Non affecté"
                    )



                    matieres = (
                        teacher.get("matieres", "")
                        or ""
                    )



                    self.teachers_section.add_row(
                        [
                            teacher.get("matricule", ""),
                            teacher.get("nom", ""),
                            teacher.get("prenom", ""),
                            teacher.get("numero_compte", "") or "",
                            (
                                f"{int(teacher['salaire_net']):,} KMF".replace(",", " ")
                                if teacher.get("salaire_net") is not None
                                else ""
                            ),
                            classe_nom,
                            matieres,
                        ],
                        row_data=teacher,
                    )



        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger les enseignants.\n\n" + str(error),
            )

    def on_add_teacher(self):
        form = TeacherForm(
            self.api_client,
            classes=self.classes_data,
            parent=self,
        )



        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_teacher_save)



        self.show_form(form)



    def on_teacher_save(self, data: Dict[str, Any]):
        payload = dict(data)
        teacher_id = payload.pop("id", None)



        try:
            if teacher_id is None:
                self.api_client.request(
                    "POST",
                    "/api/teachers",
                    json=payload,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "PUT",
                    f"/api/teachers/{int(teacher_id)}",
                    json=payload,
                    authenticated=True,
                )



            QMessageBox.information(self, "Succès", "Enseignant enregistré avec succès.")



            self.go_back()
            self.load_teachers()



        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))



    def on_edit_teacher(self):
        teacher_data = self.teachers_section.get_selected_data()



        if not teacher_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner un enseignant."
            )
            return



        form = TeacherForm(
            self.api_client,
            teacher_data=teacher_data,
            classes=self.classes_data,
            parent=self,
        )



        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_teacher_save)



        self.show_form(form)



    def on_delete_teacher(self):
        teacher_data = self.teachers_section.get_selected_data()




        if not teacher_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner un enseignant."
            )
            return




        teacher_id = teacher_data.get("id")
        teacher_nom = teacher_data.get("nom", "")




        if not teacher_id:
            QMessageBox.warning(
                self, "Erreur", "Identifiant de l'enseignant introuvable."
            )
            return




        reply = QMessageBox.question(
            self,
            "Confirmation",
            f"Voulez-vous supprimer l'enseignant « {teacher_nom} » ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )




        if reply != QMessageBox.Yes:
            return




        try:
            self.api_client.request(
                "DELETE",
                f"/api/teachers/{int(teacher_id)}",
                authenticated=True,
            )


            QMessageBox.information(self, "Succès", "Enseignant supprimé avec succès.")


            self.load_teachers()


        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))



    def _hbox_recherche_employee(self):
        box = QHBoxLayout()
        box.addWidget(self.employee_search_input)

        self.btn_import_employees = QPushButton("📥 Importer Employé")
        self.btn_import_employees.clicked.connect(
            self.on_import_employees
        )
        box.addWidget(self.btn_import_employees)

        return box

    def load_employees(self):
        self.employees_section.clear_table()
        self.employees_data = []

        try:
            search_value = self.employee_search_input.text().strip()
            params = {}
            if search_value:
                params["search"] = search_value

            data = self.api_client.request(
                "GET",
                "/api/employees",
                params=params,
                authenticated=True,
            )

            if isinstance(data, list):
                self.employees_data = data
                for employee in data:
                    salaire = employee.get("salaire_net")
                    salaire_txt = (
                        f"{int(salaire):,} KMF".replace(",", " ")
                        if salaire is not None
                        else ""
                    )
                    date_txt = str(
                        employee.get("date_recrutee") or ""
                    )[:10]
                    if date_txt:
                        try:
                            annee, mois, jour = date_txt.split("-")
                            date_txt = f"{jour}/{mois}/{annee}"
                        except Exception:
                            pass

                    self.employees_section.add_row(
                        [
                            employee.get("matricule", ""),
                            employee.get("nom", ""),
                            employee.get("prenom", ""),
                            employee.get("numero_compte", "") or "",
                            salaire_txt,
                            employee.get("service_affecte", "") or "",
                            date_txt,
                        ],
                        row_data=employee,
                    )
        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger les employés.\n\n" + str(error),
            )


    def on_import_employees(self):
        chemin, _ = QFileDialog.getOpenFileName(
            self,
            "Sélectionner le fichier Excel",
            "",
            "Fichiers Excel (*.xlsx *.xls)",
        )

        if not chemin:
            return

        try:
            classeur = openpyxl.load_workbook(chemin, data_only=True)
            feuille = classeur.active

            # Lire les en-tetes (1ere ligne)
            en_tetes = {}
            for col in range(1, feuille.max_column + 1):
                valeur = feuille.cell(row=1, column=col).value
                if valeur:
                    en_tetes[str(valeur).strip().lower()] = col

            colonnes_requises = ["nom", "prénom"]
            manquantes = [
                h for h in colonnes_requises if h not in en_tetes
            ]
            if manquantes:
                QMessageBox.warning(
                    self,
                    "Colonnes manquantes",
                    "Le fichier doit contenir au minimum les colonnes : "
                    "Nom, Prénom.\n\n"
                    "Colonnes attendues : Nom, Prénom, Service affecté, "
                    "Salaire Net, N° de Compte.\n\n"
                    "Colonnes trouvées : "
                    + ", ".join(en_tetes.keys()),
                )
                return

            def col(*noms):
                for nom in noms:
                    if nom in en_tetes:
                        return en_tetes[nom]
                return None

            col_nom = col("nom")
            col_prenom = col("prénom", "prenom")
            col_service = col("service affecté", "service affecte", "service")
            col_salaire = col("salaire net", "salaire")
            col_compte = col("n° de compte", "n de compte", "numero de compte")

            succes = 0
            erreurs = []

            for ligne in range(2, feuille.max_row + 1):
                nom = feuille.cell(row=ligne, column=col_nom).value
                prenom = feuille.cell(
                    row=ligne, column=col_prenom
                ).value

                if not nom or not prenom:
                    continue

                salaire_txt = feuille.cell(
                    row=ligne, column=col_salaire
                ).value if col_salaire else None
                salaire_chiffres = "".join(
                    ch for ch in str(salaire_txt or "") if ch.isdigit()
                )

                payload = {
                    "nom": str(nom).strip(),
                    "prenom": str(prenom).strip(),
                    "service_affecte": (
                        str(
                            feuille.cell(
                                row=ligne, column=col_service
                            ).value
                        ).strip()
                        if col_service
                        and feuille.cell(row=ligne, column=col_service).value
                        else None
                    ),
                    "salaire_net": (
                        float(salaire_chiffres)
                        if salaire_chiffres
                        else None
                    ),
                    "numero_compte": (
                        str(
                            feuille.cell(
                                row=ligne, column=col_compte
                            ).value
                        ).strip()
                        if col_compte
                        and feuille.cell(row=ligne, column=col_compte).value
                        else None
                    ),
                    "is_active": True,
                }

                try:
                    self.api_client.request(
                        "POST",
                        "/api/employees",
                        json=payload,
                        authenticated=True,
                    )
                    succes += 1
                except Exception as erreur:
                    erreurs.append(
                        f"Ligne {ligne} ({nom}) : {erreur}"
                    )

            message = f"{succes} employé(s) importé(s) avec succès."
            if erreurs:
                message += (
                    "\n\n"
                    + str(len(erreurs))
                    + " erreur(s) :\n"
                    + "\n".join(erreurs[:10])
                )

            if succes:
                QMessageBox.information(
                    self, "Import terminé", message
                )
            else:
                QMessageBox.warning(
                    self, "Import terminé", message
                )

            self.load_employees()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur d'import",
                "Impossible de lire le fichier Excel.\n\n" + str(error),
            )

    def on_add_employee(self):
        form = EmployeeForm(
            self.api_client,
            parent=self,
        )
        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_employee_save)
        self.show_form(form)

    def on_employee_save(self, data: Dict[str, Any]):
        payload = dict(data)
        employee_id = payload.pop("id", None)

        try:
            if employee_id is None:
                self.api_client.request(
                    "POST",
                    "/api/employees",
                    json=payload,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "PUT",
                    f"/api/employees/{int(employee_id)}",
                    json=payload,
                    authenticated=True,
                )

            QMessageBox.information(
                self, "Succès", "Employé enregistré avec succès."
            )
            self.go_back()
            self.load_employees()

        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    def on_edit_employee(self):
        employee_data = self.employees_section.get_selected_data()

        if not employee_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner un employé."
            )
            return

        form = EmployeeForm(
            self.api_client,
            employee_data=employee_data,
            parent=self,
        )
        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_employee_save)
        self.show_form(form)

    def on_delete_employee(self):
        employee_data = self.employees_section.get_selected_data()

        if not employee_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner un employé."
            )
            return

        employee_id = employee_data.get("id")
        employee_nom = employee_data.get("nom", "")

        if not employee_id:
            QMessageBox.warning(
                self, "Erreur", "Identifiant de l'employé introuvable."
            )
            return

        reply = QMessageBox.question(
            self,
            "Confirmation",
            f"Voulez-vous supprimer l'employé « {employee_nom} » ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply != QMessageBox.Yes:
            return

        try:
            self.api_client.request(
                "DELETE",
                f"/api/employees/{int(employee_id)}",
                authenticated=True,
            )
            QMessageBox.information(
                self, "Succès", "Employé supprimé avec succès."
            )
            self.load_employees()

        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    def on_teacher_double_click(self, item):
        teacher_data = self.teachers_section.get_selected_data()




        if not teacher_data:
            return




        classe_nom = "Non affecté"




        for classe in self.classes_data:
            if classe.get("id") == teacher_data.get("classe_id"):
                classe_nom = classe.get("nom", "")




        dialog = TeacherDetailDialog(
            teacher_data,
            classe_nom=classe_nom,
            parent=self,
        )


        dialog.exec()

    # ==========================================================
    # MATIÈRES
    # ==========================================================


    def load_subjects(self):
        self.subjects_section.clear_table()
        self.subjects_data = []


        try:
            self.subjects_data = self.settings_service.get_subjects_settings()


            def categorie_de(subject):
                category_id = subject.get("category_id")
                category_name = (
                    subject.get("category_nom")
                    or subject.get("category_name")
                )

                if not category_name and category_id is not None:
                    if category_id == 1:
                        category_name = "Maternelle"
                    elif category_id == 2:
                        category_name = "Primaire"
                    elif category_id == 3:
                        category_name = "Collège"
                    else:
                        category_name = str(category_id)

                return str(category_name or "").lower()

            self.subjects_data = sorted(
                self.subjects_data,
                key=lambda s: (
                    categorie_de(s),
                    s.get("ordre", 0) or 0,
                    str(s.get("nom", "")).lower(),
                ),
            )

            for subject in self.subjects_data:
                active = bool(subject.get("is_active", True))


                category_id = subject.get("category_id")
                category_name = (
                    subject.get("category_nom")
                    or subject.get("category_name")
                )


                if not category_name and category_id is not None:
                    if category_id == 1:
                        category_name = "Maternelle"
                    elif category_id == 2:
                        category_name = "Primaire"
                    elif category_id == 3:
                        category_name = "Collège"
                    else:
                        category_name = str(category_id)


                coefficient = subject.get("coefficient", "")


                class_name = (
                    subject.get("class_nom")
                    or subject.get("class_name")
                    or str(subject.get("class_id", ""))
                )
                classes_names = ", ".join(
                    c.get("class_nom") or ""
                    for c in subject.get("classes", [])
                    if c.get("class_nom")
                ) or "Aucune classe"

                self.subjects_section.add_row(
                    [
                        subject.get("nom", ""),
                        subject.get("description", ""),
                        category_name,
                        subject.get("coefficient", ""),
                        classes_names,
                        "Active" if active else "Inactive",
                    ],
                    row_data=subject,
                )


        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger les matières.\n\n" + str(error),
            )


    def on_add_subject(self):
        form = SubjectForm(self.api_client, parent=self)


        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_subject_save)


        self.show_form(form)


    def on_edit_subject(self):
        subject_data = self.subjects_section.get_selected_data()


        if not subject_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner une matière."
            )
            return


        form = SubjectForm(
            self.api_client,
            subject_data=subject_data,
            parent=self,
        )


        form.back_requested.connect(self.go_back)
        form.save_requested.connect(self.on_subject_save)


        self.show_form(form)


    def on_subject_save(self, data: Dict[str, Any]):
        payload = dict(data)
        subject_id = payload.pop("id", None)

        try:
            if subject_id is None:
                self.settings_service.create_subject(payload)
            else:
                self.settings_service.update_subject(
                    int(subject_id),
                    payload,
                )

            QMessageBox.information(
                self,
                "Succès",
                "Matière enregistrée.",
            )

            self.go_back()
            self.load_subjects()

        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    def on_delete_subject(self):
        subject_data = self.subjects_section.get_selected_data()


        if not subject_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner une matière."
            )
            return


        subject_id = subject_data.get("id")
        subject_name = subject_data.get("nom", "")


        if not subject_id:
            QMessageBox.warning(
                self, "Erreur", "Identifiant de matière introuvable."
            )
            return


        reply = QMessageBox.question(
            self,
            "Confirmation",
            f"Voulez-vous supprimer la matière « {subject_name} » ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )


        if reply != QMessageBox.Yes:
            return


        try:
            self.settings_service.delete_subject(int(subject_id))


            QMessageBox.information(self, "Succès", "Matière supprimée.")


            self.load_subjects()


        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


    # ==========================================================
    # RÈGLES D'ÉVALUATION
    # ==========================================================


    def load_evals(self):
        self.evals_section.clear_table()
        self.evals_data = []


        try:
            self.evals_data = self.settings_service.get_class_evaluation_rules()


            for evaluation in self.evals_data:
                class_name = evaluation.get(
                    "classe_nom",
                    evaluation.get("class_nom", "N/A"),
                )


                category_name = (
                    evaluation.get("categorie_classe", "")
                    or evaluation.get("category_nom", "")
                    or "N/A"
                )


                code = evaluation.get("code")


                if code:
                    note_text = str(code)
                else:
                    note_min = evaluation.get("note_min")
                    note_max = evaluation.get("note_max")


                    if note_min is not None and note_max is not None:
                        note_text = f"{note_min} - {note_max}"
                    else:
                        note_text = ""


                active = bool(evaluation.get("is_active", True))


                self.evals_section.add_row(
                    [
                        class_name,
                        category_name,
                        note_text,
                        evaluation.get("appreciation", ""),
                        "Active" if active else "Inactive",
                    ],
                    row_data=evaluation,
                )


        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger les règles d'évaluation.\n\n" + str(error),
            )


    def on_select_all_evals(self):
        table = self.evals_section.table
        if table.selectionMode() != QTableWidget.SelectionMode.MultiSelection:
            table.setSelectionMode(
                QTableWidget.SelectionMode.MultiSelection
            )
            table.selectAll()
            self.btn_select_all_evals.setText(
                "Désélectionner tout"
            )
        else:
            table.clearSelection()
            table.setSelectionMode(
                QTableWidget.SelectionMode.SingleSelection
            )
            self.btn_select_all_evals.setText(
                "Sélectionner tout"
            )

    def on_add_eval(self):
        form = EvaluationForm(parent=self, classes=self.classes_data)


        if form.exec() != QDialog.Accepted:
            return


        try:
            donnees = form.get_data()
            for data in donnees:
                self.settings_service.create_class_evaluation_rule(data)


            QMessageBox.information(self, "Succès", "Règle enregistrée avec succès.")


            self.load_evals()
            self.load_teachers()

        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


    def on_edit_eval(self):
        evaluation = self.evals_section.get_selected_data()


        if not evaluation:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner une règle."
            )
            return


        form = EvaluationForm(
            parent=self,
            classes=self.classes_data,
            rule_data=evaluation,
        )


        if form.exec() != QDialog.Accepted:
            return


        evaluation_id = evaluation.get("id")


        if not evaluation_id:
            QMessageBox.warning(
                self, "Erreur", "Identifiant de règle introuvable."
            )
            return


        try:
            donnees = form.get_data()
            self.settings_service.update_class_evaluation_rule(
                int(evaluation_id),
                donnees[0] if donnees else {},
            )


            QMessageBox.information(self, "Succès", "Règle modifiée avec succès.")


            self.load_evals()


        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


    def on_delete_eval(self):
        table = self.evals_section.table
        selection = table.selectionModel().selectedRows()

        evaluations = []
        for index in selection:
            row = index.row()
            table.setCurrentCell(row, 0)
            data = self.evals_section.get_selected_data()
            if data and data.get("id"):
                evaluations.append(data)

        if not evaluations:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez sélectionner au moins une règle.",
            )
            return

        reply = QMessageBox.question(
            self,
            "Confirmation",
            (
                f"Voulez-vous supprimer {len(evaluations)} "
                "règle(s) sélectionnée(s) ?"
            ),
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply != QMessageBox.Yes:
            return

        supprimees = 0
        erreurs = []

        for evaluation in evaluations:
            evaluation_id = evaluation.get("id")
            class_name = evaluation.get(
                "classe_nom",
                evaluation.get("class_nom", "Classe inconnue"),
            )
            try:
                self.settings_service.delete_class_evaluation_rule(
                    int(evaluation_id)
                )
                supprimees += 1
            except Exception as error:
                erreurs.append(
                    f"{class_name} : {error}"
                )

        if erreurs:
            QMessageBox.warning(
                self,
                "Suppression partielle",
                (
                    f"{supprimees} règle(s) supprimée(s).\n\n"
                    "Erreurs :\n" + "\n".join(erreurs)
                ),
            )
        else:
            QMessageBox.information(
                self,
                "Succès",
                f"{supprimees} règle(s) supprimée(s) avec succès.",
            )

        self.load_evals()


    # ==========================================================
    # OUTILS
    # ==========================================================



    # ==========================================================
    # PARAMÉTRAGE BULLETINS (PRIMAIRE)
    # ==========================================================


    def load_bulletin_settings(self):
        self.bulletin_section.clear_table()
        self.bulletin_data = []

        try:
            self.bulletin_data = self.settings_service.get_bulletin_settings()

            for setting in self.bulletin_data:
                self.bulletin_section.add_row(
                    [
                        setting.get("matiere", ""),
                        setting.get("description", ""),
                        f"{setting.get('competence_10', 10)}/{setting.get('competence_7', 7)}/{setting.get('competence_5', 5)}",
                        f"{setting.get('maitrise_8', 8)}/{setting.get('maitrise_6', 6)}/{setting.get('maitrise_0', 0)}",
                        setting.get("niveau", "Primaire"),
                    ],
                    row_data=setting,
                )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger le paramétrage des bulletins.\n\n" + str(error),
            )


    def on_add_bulletin_setting(self):
        QMessageBox.information(
            self,
            "Info",
            "Formulaire de paramétrage complet en cours de développement.",
        )


    def on_edit_bulletin_setting(self):
        setting_data = self.bulletin_section.get_selected_data()

        if not setting_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner un paramétrage."
            )
            return

        QMessageBox.information(
            self,
            "Info",
            "Formulaire de modification en cours de développement.",
        )

    # ==========================================================
    # PARAMÉTRAGE BULLETINS (PRIMAIRE)
    # ==========================================================


    def load_bulletin_settings(self):
        self.bulletin_section.clear_table()
        self.bulletin_data = []
        self.teachers_data: List[Dict[str, Any]] = []

        try:
            self.bulletin_data = self.settings_service.get_bulletin_settings()

            for setting in self.bulletin_data:
                self.bulletin_section.add_row(
                    [
                        setting.get("matiere", ""),
                        setting.get("description", ""),
                        f"{setting.get('competence_10', 10)}/{setting.get('competence_7', 7)}/{setting.get('competence_5', 5)}",
                        f"{setting.get('maitrise_8', 8)}/{setting.get('maitrise_6', 6)}/{setting.get('maitrise_0', 0)}",
                        setting.get("niveau", "Primaire"),
                    ],
                    row_data=setting,
                )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible de charger le paramétrage des bulletins.\n\n" + str(error),
            )


    def on_add_bulletin_setting(self):
        from views.bulletin_settings_view import BulletinSettingsView
        
        self.bulletin_modal = QDialog(self)
        self.bulletin_modal.setWindowTitle("📊 Paramétrage des Bulletins")
        self.bulletin_modal.setMinimumSize(900, 700)
        
        bulletin_widget = BulletinSettingsView(self.api_client)
        bulletin_widget.back_clicked.connect(self.bulletin_modal.reject)
        bulletin_widget.save_requested.connect(self.on_bulletin_settings_saved)
        
        layout = QVBoxLayout(self.bulletin_modal)
        layout.addWidget(bulletin_widget)
        
        self.bulletin_modal.exec()


    def on_edit_bulletin_setting(self):
        setting_data = self.bulletin_section.get_selected_data()

        if not setting_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner un paramétrage à modifier."
            )
            return

        from views.bulletin_settings_view import BulletinSettingsView
        
        self.bulletin_modal = QDialog(self)
        self.bulletin_modal.setWindowTitle("📊 Modifier le Paramétrage")
        self.bulletin_modal.setMinimumSize(900, 700)
        
        bulletin_widget = BulletinSettingsView(self.api_client)
        bulletin_widget.back_clicked.connect(self.bulletin_modal.reject)
        bulletin_widget.save_requested.connect(self.on_bulletin_settings_saved)
        
        layout = QVBoxLayout(self.bulletin_modal)
        layout.addWidget(bulletin_widget)
        
        self.bulletin_modal.exec()


    def on_delete_bulletin_setting(self):
        setting_data = self.bulletin_section.get_selected_data()

        if not setting_data:
            QMessageBox.warning(
                self, "Sélection requise", "Veuillez sélectionner un paramétrage à supprimer."
            )
            return

        matiere = setting_data.get("matiere", "")
        description = setting_data.get("description", "")

        reply = QMessageBox.question(
            self,
            "Confirmation",
            f"Voulez-vous vraiment supprimer le paramétrage :\n\n📖 {matiere} - {description}\n\nCette action est irréversible.",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )

        if reply != QMessageBox.Yes:
            return

        try:
            QMessageBox.information(
                self,
                "Info",
                "La suppression n'est pas encore implémentée.\nVous pouvez modifier les valeurs à 0 si besoin.",
            )
            self.load_bulletin_settings()
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


    def on_bulletin_settings_saved(self, all_settings: list):
        self.load_bulletin_settings()
        QMessageBox.information(
            self,
            "Succès",
            f"{len(all_settings)} paramétrages enregistrés avec succès !",
        )

        if not value:
            return ""


        text = str(value)[:10]


        try:
            from PySide6.QtCore import QDate


            parsed = QDate.fromString(text, "dd/MM/yyyy")
            if parsed.isValid():
                return parsed.toString("dd/MM/yyyy")
        except Exception:
            pass


        return text


    @staticmethod
    def format_date(value: Any) -> str:
        if not value:
            return ""
        
        text = str(value)[:10]
        
        try:
            from PySide6.QtCore import QDate
            
            parsed = QDate.fromString(text, "dd/MM/yyyy")
            if parsed.isValid():
                return parsed.toString("dd/MM/yyyy")
        except Exception:
            pass
        
        return text


# ==========================================================
# ONGLET PRODUIT
# ==========================================================

    CATALOGUE_MODULES = {
        "Devoirs Scolaires": ["Devoirs Scolaires"],
        "Module mobile": ["Notes", "Paramétrage", "Aperçu"],
        "Scolarité": [
            "Élèves",
            "Ajouter un nouvel élève",
            "Modifier l'élève",
            "Supprimer",
            "Bulletin",
            "Bulletins multiples",
            "Paiement",
            "Trésorerie",
            "Convocation",
            "Créer Un CS",
            "Créer Un CR",
            "Paiements",
            "Évaluations",
            "Édition des notes",
            "Paramétrage d'affichage",
            "Aperçu du bulletin",
        ],
        "Boutique Scolaire": [
            "Approvisionnement",
            "Vente",
            "Etat de Vente",
        ],
        "Comptabilité": [
            "Dépenses",
            "Recettes",
            "Immobilisations",
            "Amortissements",
            "Synthèse mensuelle",
        ],
        "Transport": [
            "Abonnement",
            "Paiement",
            "Gestion des Bus",
            "Etat Carburant du Bus",
            "Etat Mécanique",
        ],
        "Paie": [
            "Édition de Salaire",
            "Bulletin de paie",
        ],
        "Administration": [
            "Classes",
            "Années scolaires",
            "Matières",
            "Disciplines par classe",
            "Évaluations",
            "Écolage",
            "Enseignant",
            "Employé Enoumeco",
            "Produit",
            "Produits Enoumeco",
            "Paramètre des Utilisateurs",
            "Maintenance",
        ],
        "Bulletins": [
            "Édition des notes",
            "Paramétrage d'affichage",
            "Aperçu du bulletin",
        ],
        "Avancement d'Ecolage": [
            "Avancement d'Ecolage",
        ],
        "Évaluation des ponctualités": [
            "Évaluation des ponctualités",
        ],
        "Recouvrement": [
            "Recouvrement",
        ],
    }

    def _onglet_utilisateurs(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        barre = QHBoxLayout()
        for texte, slot in (
            ("Actualiser", self._charger_utilisateurs),
            ("Nouveau", lambda: self._dialog_utilisateur(None)),
            ("Modifier", self._modifier_utilisateur),
            ("Supprimer", self._supprimer_utilisateur),
            ("Permissions", self._dialog_permissions),
            ("Historique connexions", self._historique_connexions),
            ("Importer matricules", self._importer_matricules),
        ):
            btn = QPushButton(texte)
            btn.clicked.connect(slot)
            barre.addWidget(btn)
        barre.addStretch()
        layout.addLayout(barre)
        self.table_utilisateurs = QTableWidget()
        self.table_utilisateurs.setColumnCount(7)
        self.table_utilisateurs.setHorizontalHeaderLabels([
            "ID", "Matricule", "Nom complet",
            "Rôle", "Fonction", "Actif", "Dernière connexion",
        ])
        self.table_utilisateurs.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_utilisateurs.setSelectionBehavior(
            QTableWidget.SelectRows
        )
        layout.addWidget(self.table_utilisateurs)
        self._charger_utilisateurs()
        return widget

    def _charger_utilisateurs(self):
        try:
            reponse = self.api_client.request(
                "GET", "/api/users", authenticated=True
            )
            utilisateurs = reponse if isinstance(reponse, list) else []
        except Exception as error:
            QMessageBox.warning(
                self, "Utilisateurs",
                "Impossible de charger les utilisateurs.\n\n" + str(error)
            )
            return
        self.table_utilisateurs.setRowCount(0)
        for u in utilisateurs:
            row = self.table_utilisateurs.rowCount()
            self.table_utilisateurs.insertRow(row)
            valeurs = [
                str(u.get("id") or ""),
                str(u.get("matricule") or ""),
                str(u.get("nom_complet") or ""),
                str(u.get("role") or ""),
                str(u.get("fonction") or ""),
                "Oui" if u.get("actif") else "Non",
                str(u.get("derniere_connexion") or "Jamais"),
            ]
            for col, val in enumerate(valeurs):
                self.table_utilisateurs.setItem(
                    row, col, QTableWidgetItem(val)
                )

    def _utilisateur_selectionne(self):
        row = self.table_utilisateurs.currentRow()
        if row < 0:
            QMessageBox.warning(
                self, "Utilisateurs",
                "Veuillez selectionner un utilisateur."
            )
            return None
        return {
            "id": int(self.table_utilisateurs.item(row, 0).text()),
            "matricule": self.table_utilisateurs.item(row, 1).text(),
            "nom_complet": self.table_utilisateurs.item(row, 2).text(),
            "role": self.table_utilisateurs.item(row, 3).text(),
            "fonction": self.table_utilisateurs.item(row, 4).text() if self.table_utilisateurs.item(row, 4) else "",
        }

    def _dialog_utilisateur(self, utilisateur):
        dialog = QDialog(self)
        dialog.setWindowTitle(
            "Modifier l'utilisateur"
            if utilisateur else "Nouvel utilisateur"
        )
        form = QFormLayout(dialog)
        champ_matricule = QLineEdit(
            utilisateur["matricule"] if utilisateur else ""
        )
        champ_nom = QLineEdit(
            utilisateur["nom_complet"] if utilisateur else ""
        )
        champ_role = QComboBox()
        champ_role.addItems([
            "utilisateur", "admin", "administrateur", "super_admin",
        ])
        if utilisateur:
            champ_role.setCurrentText(utilisateur["role"])
        champ_mdp = QLineEdit()
        champ_mdp.setEchoMode(QLineEdit.Password)
        champ_mdp.setPlaceholderText(
            "Laisser vide pour ne pas changer"
            if utilisateur else "Mot de passe initial"
        )
        form.addRow("Matricule :", champ_matricule)
        form.addRow("Nom complet :", champ_nom)
        form.addRow("Rôle :", champ_role)
        champ_fonction = QLineEdit(utilisateur.get("fonction", "") if utilisateur else "")
        form.addRow("Fonction :", champ_fonction)
        form.addRow("Mot de passe :", champ_mdp)
        boutons = QHBoxLayout()
        btn_ok = QPushButton("Enregistrer")
        btn_annuler = QPushButton("Annuler")
        btn_annuler.clicked.connect(dialog.reject)
        boutons.addWidget(btn_ok)
        boutons.addWidget(btn_annuler)
        form.addRow(boutons)
        def enregistrer():
            payload = {
                "matricule": champ_matricule.text().strip(),
                "nom_complet": champ_nom.text().strip(),
                "role": champ_role.currentText(),
                "fonction": champ_fonction.text().strip(),
            }
            if champ_mdp.text():
                payload["mot_de_passe"] = champ_mdp.text()
            try:
                if utilisateur:
                    self.api_client.request(
                        "PUT",
                        "/api/users/" + str(utilisateur["id"]),
                        json=payload,
                        authenticated=True,
                    )
                else:
                    self.api_client.request(
                        "POST", "/api/users",
                        json=payload, authenticated=True,
                    )
                dialog.accept()
                self._charger_utilisateurs()
            except Exception as error:
                QMessageBox.warning(
                    self, "Utilisateurs",
                    "Enregistrement impossible.\n\n" + str(error)
                )
        btn_ok.clicked.connect(enregistrer)
        dialog.exec()

    def _modifier_utilisateur(self):
        utilisateur = self._utilisateur_selectionne()
        if utilisateur:
            self._dialog_utilisateur(utilisateur)

    def _supprimer_utilisateur(self):
        utilisateur = self._utilisateur_selectionne()
        if not utilisateur:
            return
        if QMessageBox.question(
            self, "Supprimer",
            "Supprimer l'utilisateur "
            + utilisateur["matricule"] + " ?"
        ) != QMessageBox.Yes:
            return
        try:
            self.api_client.request(
                "DELETE",
                "/api/users/" + str(utilisateur["id"]),
                authenticated=True,
            )
            self._charger_utilisateurs()
        except Exception as error:
            QMessageBox.warning(
                self, "Utilisateurs",
                "Suppression impossible.\n\n" + str(error)
            )

    def _dialog_permissions(self):
        utilisateur = self._utilisateur_selectionne()
        if not utilisateur:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(
            "Permissions - " + utilisateur["matricule"]
        )
        dialog.setMinimumWidth(520)
        layout = QVBoxLayout(dialog)
        table = QTableWidget()
        table.setColumnCount(3)
        table.setHorizontalHeaderLabels([
            "Module", "Onglet", "Accès",
        ])
        lignes = []
        for module, onglets in self.CATALOGUE_MODULES.items():
            for onglet in onglets:
                lignes.append((module, onglet))
        table.setRowCount(len(lignes))
        for row, (module, onglet) in enumerate(lignes):
            table.setItem(row, 0, QTableWidgetItem(module))
            table.setItem(row, 1, QTableWidgetItem(onglet))
            case = QTableWidgetItem()
            case.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            case.setCheckState(Qt.Unchecked)
            table.setItem(row, 2, case)
        try:
            existantes = self.api_client.request(
                "GET",
                "/api/users/" + str(utilisateur["id"]) + "/permissions",
                authenticated=True,
            )
            for perm in existantes:
                for row in range(table.rowCount()):
                    if (
                        table.item(row, 0).text() == perm.get("module")
                        and table.item(row, 1).text() == perm.get("onglet")
                    ):
                        table.item(row, 2).setCheckState(
                            Qt.Checked if perm.get("peut_acceder")
                            else Qt.Unchecked
                        )
        except Exception:
            pass
        layout.addWidget(table)
        boutons = QHBoxLayout()
        btn_ok = QPushButton("Enregistrer")
        btn_annuler = QPushButton("Annuler")
        btn_annuler.clicked.connect(dialog.reject)
        boutons.addWidget(btn_ok)
        boutons.addWidget(btn_annuler)
        layout.addLayout(boutons)
        def enregistrer():
            permissions = []
            for row in range(table.rowCount()):
                permissions.append({
                    "module": table.item(row, 0).text(),
                    "onglet": table.item(row, 1).text(),
                    "peut_acceder": (
                        table.item(row, 2).checkState() == Qt.Checked
                    ),
                })
            try:
                self.api_client.request(
                    "PUT",
                    "/api/users/" + str(utilisateur["id"]) + "/permissions",
                    json={"permissions": permissions},
                    authenticated=True,
                )
                dialog.accept()
            except Exception as error:
                QMessageBox.warning(
                    self, "Permissions",
                    "Enregistrement impossible.\n\n" + str(error)
                )
        btn_ok.clicked.connect(enregistrer)
        dialog.exec()

    def _historique_connexions(self):
        dialog = QDialog(self)
        dialog.setWindowTitle("Historique des connexions")
        dialog.setMinimumWidth(640)
        layout = QVBoxLayout(dialog)
        table = QTableWidget()
        table.setColumnCount(4)
        table.setHorizontalHeaderLabels([
            "Matricule", "Date/Heure", "Résultat", "Adresse IP",
        ])
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(table)
        try:
            entrees = self.api_client.request(
                "GET", "/api/users/historique-connexions",
                authenticated=True,
            )
            table.setRowCount(len(entrees))
            for row, h in enumerate(entrees):
                valeurs = [
                    str(h.get("matricule") or ""),
                    str(h.get("horodatage") or ""),
                    "Succès" if h.get("succes") else "Échec",
                    str(h.get("adresse_ip") or ""),
                ]
                for col, val in enumerate(valeurs):
                    table.setItem(row, col, QTableWidgetItem(val))
        except Exception as error:
            QMessageBox.warning(
                self, "Historique",
                "Chargement impossible.\n\n" + str(error)
            )
        btn_fermer = QPushButton("Fermer")
        btn_fermer.clicked.connect(dialog.accept)
        layout.addWidget(btn_fermer)
        dialog.exec()

    def _importer_matricules(self):
        if QMessageBox.question(
            self, "Importer",
            "Remplacer les utilisateurs (sauf admins) par les "
            "employés de l'ETAT SALARIAL ?\n"
            "Mot de passe par défaut : enoumeco123"
        ) != QMessageBox.Yes:
            return
        utilisateurs = []
        for endpoint in ("/api/employees",):
            try:
                donnees = self.api_client.request(
                    "GET", endpoint, authenticated=True
                )
            except Exception as error:
                QMessageBox.warning(
                    self, "Import",
                    "Impossible de charger " + endpoint
                    + "\n\n" + str(error)
                )
                continue
            for e in donnees if isinstance(donnees, list) else []:
                matricule = str(
                    e.get("matricule") or e.get("code") or ""
                ).strip()
                if not matricule:
                    continue
                nom = " ".join(filter(None, [
                    e.get("nom"), e.get("prenom"),
                ])) or matricule
                utilisateurs.append({
                    "matricule": matricule,
                    "nom_complet": nom,
                    "role": "utilisateur",
                })
        if not utilisateurs:
            QMessageBox.warning(
                self, "Import",
                "Aucun matricule trouvé à importer."
            )
            return
        try:
            reponse = self.api_client.request(
                "POST", "/api/users/importer",
                json={"utilisateurs": utilisateurs, "remplacer": True},
                authenticated=True,
            )
            QMessageBox.information(
                self, "Import",
                "Import terminé.\n"
                "Créés : " + str(reponse.get("crees")) + "\n"
                "Déjà existants : " + str(reponse.get("ignores"))
            )
            self._charger_utilisateurs()
        except Exception as error:
            QMessageBox.warning(
                self, "Import",
                "Import impossible.\n\n" + str(error)
            )

class ProduitTab(QWidget):
    def __init__(self, api_client=None, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.produit_en_modification = None
        self.produits_data = []
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)

        titre = QLabel("Gestion des Produits")
        f = QFont("Times New Roman", 30)
        f.setBold(True)
        titre.setFont(f)
        titre.setAlignment(Qt.AlignCenter)
        layout.addWidget(titre)

        form = QFormLayout()
        self.input_nom = QLineEdit()
        self.input_nom.setPlaceholderText("Nom du produit")
        self.input_reference = QLineEdit()
        self.input_reference.setPlaceholderText("Référence")
        self.input_prix = QLineEdit()
        self.input_prix.setPlaceholderText("Exemple : 5000 (KMF)")
        self.spin_quantite = QSpinBox()
        self.spin_quantite.setRange(0, 1000000)
        self.spin_quantite.setSpecialValueText(" ")
        self.date_expiration = QDateEdit(QDate.currentDate())
        self.date_expiration.setCalendarPopup(True)
        self.date_enregistrement = QDateEdit(QDate.currentDate())
        self.date_enregistrement.setCalendarPopup(True)
        self.input_montant = QLineEdit()
        self.input_montant.setReadOnly(True)
        self.input_montant.setPlaceholderText(
            "Calcul automatique : Prix x Quantité"
        )

        form.addRow("Nom du produit :", self.input_nom)
        form.addRow("Référence :", self.input_reference)
        form.addRow("Prix d'achat (KMF) :", self.input_prix)

        self.input_prix_vente = QLineEdit()
        self.input_prix_vente.setPlaceholderText(
            "Exemple : 6000 (KMF)"
        )
        form.addRow("Prix de vente (KMF) :", self.input_prix_vente)
        form.addRow("Quantité :", self.spin_quantite)

        self.spin_quantite_initiale = QSpinBox()
        self.spin_quantite_initiale.setRange(0, 1000000)
        # Champ conserve en interne, absent du formulaire.
        self.spin_quantite_initiale.hide()
        form.addRow("Date d'Expiration :", self.date_expiration)
        form.addRow("Date d'Enregistrement :", self.date_enregistrement)
        form.addRow("Montant Total (KMF) :", self.input_montant)
        layout.addLayout(form)

        self.input_prix.textChanged.connect(self._calculer_montant)
        self.spin_quantite.valueChanged.connect(self._calculer_montant)

        boutons = QHBoxLayout()
        btn_save = QPushButton("Enregistrer le produit")
        btn_save.clicked.connect(self.enregistrer_produit)
        btn_mod = QPushButton("Modifier")
        btn_mod.clicked.connect(self.charger_selection)
        btn_del = QPushButton("Supprimer")
        btn_del.clicked.connect(self.supprimer_produit)
        btn_cancel = QPushButton("Annuler")
        btn_cancel.clicked.connect(self.reinitialiser_formulaire)
        for b in (btn_save, btn_mod, btn_del, btn_cancel):
            boutons.addWidget(b)
        layout.addLayout(boutons)

        self.table = QTableWidget()
        self.table.setColumnCount(9)
        self.table.setHorizontalHeaderLabels(
            [
                "ID", "Nom du produit", "Référence",
                "Prix d'achat (KMF)", "Prix de vente (KMF)",
                "Quantités Restantes", "Quantité Initiale",
                "Date d'Expiration",
                "Date d'Enregistrement",
            ]
        )
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(self.table)

        self.charger_produits()

    def _calculer_montant(self):
        try:
            prix = float(self.input_prix.text() or 0)
        except ValueError:
            prix = 0
        self.input_montant.setText(
            f"{int(prix * self.spin_quantite.value()):,} KMF"
            .replace(",", " ")
        )

    def enregistrer_produit(self):
        nom = self.input_nom.text().strip()
        if not nom:
            QMessageBox.warning(self, "Produit", "Saisissez un nom.")
            return
        try:
            prix = float(self.input_prix.text() or 0)
        except ValueError:
            prix = 0
        quantite = self.spin_quantite.value()
        donnees = {
            "nom": nom,
            "reference": self.input_reference.text().strip(),
            "prix_achat": prix,
            "prix_vente": float(
                self.input_prix_vente.text().replace(" ", "") or 0
            ),
            "quantite": quantite,
            "date_expiration": self.date_expiration.date().toString("yyyy-MM-dd"),
            "date_enregistrement": self.date_enregistrement.date().toString("yyyy-MM-dd"),
            "montant_total": prix * quantite,
        }
        if self.api_client is None:
            QMessageBox.warning(
                self, "Produit", "API non disponible."
            )
            return
        try:
            if self.produit_en_modification:
                self.api_client.request(
                    "PUT",
                    f"/api/produits/{self.produit_en_modification}",
                    json=donnees,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "POST", "/api/produits",
                    json=donnees, authenticated=True,
                )
        except Exception as e:
            QMessageBox.warning(self, "Produit", str(e))
            return
        self.reinitialiser_formulaire()
        self.charger_produits()

    def charger_produits(self):
        if self.api_client is None:
            return
        try:
            self.produits_data = self.api_client.request(
                "GET", "/api/produits", authenticated=True
            )
        except Exception as e:
            QMessageBox.warning(self, "Produit", str(e))
            self.produits_data = []
        try:
            self.ventes_data = self.api_client.request(
                "GET", "/api/boutique/ventes", authenticated=True
            )
        except Exception:
            self.ventes_data = []
        self._remplir_table()

    def _remplir_table(self):
        self.table.setRowCount(0)
        total = 0
        total_vente = 0
        for pr in self.produits_data:
            row = self.table.rowCount()
            self.table.insertRow(row)
            valeurs = [
                pr.get("id"),
                pr.get("nom"),
                pr.get("reference"),
                f"{int(pr.get('prix_achat') or 0):,} KMF".replace(",", " "),
                f"{int(pr.get('prix_vente') or 0):,} KMF".replace(",", " "),
                pr.get("quantite"),
                (
                    int(pr.get("quantite") or 0)
                    + sum(
                        int(v.get("quantite_vendue") or 0)
                        for v in getattr(self, "ventes_data", [])
                        if v.get("produit") == pr.get("nom")
                    )
                ),
                pr.get("date_expiration", ""),
                pr.get("date_enregistrement", ""),
            ]
            for col, v in enumerate(valeurs):
                item = QTableWidgetItem(str(v if v is not None else ""))
                item.setTextAlignment(Qt.AlignCenter)
                self.table.setItem(row, col, item)
            qte_initiale = int(pr.get("quantite") or 0) + sum(
                int(v.get("quantite_vendue") or 0)
                for v in getattr(self, "ventes_data", [])
                if v.get("produit") == pr.get("nom")
            )
            total += (
                float(pr.get("prix_achat") or 0)
                * float(qte_initiale)
            )
            total_vente += (
                float(pr.get("prix_vente") or 0)
                * float(qte_initiale)
            )

        # Ligne Total : Total Achat et Total de vente
        self.table.clearSpans()
        row_total = self.table.rowCount()
        self.table.insertRow(row_total)

        lbl = QTableWidgetItem("Total")
        lbl.setFont(QFont("Times New Roman", 12, QFont.Bold))
        lbl.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.table.setItem(row_total, 0, lbl)
        self.table.setSpan(row_total, 0, 1, 3)

        total_achat_item = QTableWidgetItem(
            f"{int(total):,} KMF".replace(",", " ")
        )
        total_achat_item.setForeground(QColor("red"))
        total_achat_item.setFont(QFont("Times New Roman", 12, QFont.Bold))
        total_achat_item.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(row_total, 3, total_achat_item)

        total_vente_item = QTableWidgetItem(
            f"{int(total_vente):,} KMF".replace(",", " ")
        )
        total_vente_item.setForeground(QColor("red"))
        total_vente_item.setFont(QFont("Times New Roman", 12, QFont.Bold))
        total_vente_item.setTextAlignment(Qt.AlignCenter)
        self.table.setItem(row_total, 4, total_vente_item)

        self.table.setSpan(row_total, 6, 1, 4)

    def _produit_selectionne(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 0)
        return int(item.text()) if item and item.text().isdigit() else None

    def charger_selection(self):
        pid = self._produit_selectionne()
        if pid is None:
            QMessageBox.information(
                self, "Produit", "Sélectionnez un produit."
            )
            return
        self.produit_en_modification = pid
        for pr in self.produits_data:
            if pr.get("id") == pid:
                self.input_nom.setText(pr.get("nom") or "")
                self.input_reference.setText(pr.get("reference") or "")
                self.input_prix.setText(str(pr.get("prix_achat") or ""))
                self.input_prix_vente.setText(
                    str(pr.get("prix_vente") or "")
                )
                self.spin_quantite.setValue(int(pr.get("quantite") or 0))
                self.spin_quantite_initiale.setValue(
                    int(pr.get("quantite_initiale") or 0)
                )
                if pr.get("date_expiration"):
                    self.date_expiration.setDate(
                        QDate.fromString(pr["date_expiration"], "yyyy-MM-dd")
                    )
                if pr.get("date_enregistrement"):
                    self.date_enregistrement.setDate(
                        QDate.fromString(pr["date_enregistrement"], "yyyy-MM-dd")
                    )
                self._calculer_montant()
                break

    def supprimer_produit(self):
        pid = self._produit_selectionne()
        if pid is None:
            QMessageBox.information(
                self, "Produit", "Sélectionnez un produit."
            )
            return
        if self.api_client is None:
            return
        try:
            self.api_client.request(
                "DELETE", f"/api/produits/{pid}", authenticated=True
            )
        except Exception as e:
            QMessageBox.warning(self, "Produit", str(e))
            return
        self.reinitialiser_formulaire()
        self.charger_produits()

    def reinitialiser_formulaire(self):
        self.produit_en_modification = None
        self.input_nom.clear()
        self.input_reference.clear()
        self.input_prix.clear()
        self.spin_quantite.setValue(0)
        self.input_montant.clear()



