# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from services.api_client import APIClient, APIClientError
from services.evaluation_service import EvaluationService


class EvaluationView(QWidget):
    """Vue pour la saisie des évaluations des élèves."""

    back_clicked = Signal()
    evaluation_saved = Signal()

    def __init__(
        self,
        api_client,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)

        self.api_client = api_client
        self.evaluation_service = EvaluationService(
            api_client
        )

        self.classes_data: List[Dict[str, Any]] = []
        self.subjects_data: List[Dict[str, Any]] = []
        self.students_data: List[Dict[str, Any]] = []
        self.school_years_data: List[Dict[str, Any]] = []
        self.evaluations_data: List[Dict[str, Any]] = []

        self.init_ui()
        self.load_initial_data()

    # ========================================================
    # INTERFACE
    # ========================================================

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(20, 20, 20, 20)

        header_layout = QHBoxLayout()

        title_label = QLabel(
            "📊 Saisie des évaluations"
        )
        title_label.setFont(
            QFont("Segoe UI", 20, QFont.Bold)
        )
        title_label.setStyleSheet(
            "color: #17365d;"
        )
        header_layout.addWidget(title_label)
        header_layout.addStretch()

        btn_retour = QPushButton("← Retour")
        btn_retour.setFixedSize(130, 42)
        btn_retour.clicked.connect(
            self.back_clicked.emit
        )
        header_layout.addWidget(btn_retour)

        layout.addLayout(header_layout)

        filters_group = QGroupBox(
            "📋 Paramètres d'évaluation"
        )
        filters_layout = QGridLayout(filters_group)
        filters_layout.setSpacing(12)
        filters_layout.setContentsMargins(
            15,
            15,
            15,
            15,
        )

        self.combo_school_year = QComboBox()
        self.combo_school_year.setFixedHeight(40)

        self.combo_classe = QComboBox()
        self.combo_classe.setFixedHeight(40)

        self.combo_subject = QComboBox()
        self.combo_subject.setFixedHeight(40)

        self.combo_bimestre = QComboBox()
        self.combo_bimestre.setFixedHeight(40)

        self.add_label_and_widget(
            filters_layout,
            0,
            "Année scolaire :",
            self.combo_school_year,
        )
        self.add_label_and_widget(
            filters_layout,
            1,
            "Classe :",
            self.combo_classe,
        )
        self.add_label_and_widget(
            filters_layout,
            2,
            "Matière :",
            self.combo_subject,
        )
        self.add_label_and_widget(
            filters_layout,
            3,
            "Bimestre :",
            self.combo_bimestre,
        )

        filters_layout.setColumnStretch(2, 1)
        layout.addWidget(filters_group)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.btn_load_students = QPushButton(
            "📋 Charger les élèves"
        )
        self.btn_load_students.setFixedSize(
            220,
            48,
        )
        self.btn_load_students.clicked.connect(
            self.load_students
        )

        btn_layout.addWidget(
            self.btn_load_students
        )
        btn_layout.addStretch()

        layout.addLayout(btn_layout)

        table_group = QGroupBox(
            "📝 Liste des élèves et évaluations"
        )
        table_layout = QVBoxLayout(table_group)
        table_layout.setContentsMargins(
            10,
            10,
            10,
            10,
        )

        self.table_evaluations = QTableWidget()
        self.table_evaluations.setColumnCount(6)
        self.table_evaluations.setHorizontalHeaderLabels(
            [
                "Matricule",
                "Nom et prénom",
                "Note / Code",
                "Appréciation",
                "Commentaire",
                "Actions",
            ]
        )

        header = (
            self.table_evaluations.horizontalHeader()
        )
        header.setSectionResizeMode(
            0,
            QHeaderView.ResizeToContents,
        )
        header.setSectionResizeMode(
            1,
            QHeaderView.Stretch,
        )
        header.setSectionResizeMode(
            2,
            QHeaderView.ResizeToContents,
        )
        header.setSectionResizeMode(
            3,
            QHeaderView.ResizeToContents,
        )
        header.setSectionResizeMode(
            4,
            QHeaderView.Stretch,
        )
        header.setSectionResizeMode(
            5,
            QHeaderView.ResizeToContents,
        )

        self.table_evaluations.verticalHeader().setVisible(
            False
        )
        self.table_evaluations.setAlternatingRowColors(
            True
        )
        self.table_evaluations.setEditTriggers(
            QTableWidget.NoEditTriggers
        )

        table_layout.addWidget(
            self.table_evaluations
        )
        layout.addWidget(table_group)

        save_layout = QHBoxLayout()
        save_layout.addStretch()

        self.btn_save_all = QPushButton(
            "💾 Enregistrer toutes les évaluations"
        )
        self.btn_save_all.setFixedSize(
            300,
            52,
        )
        self.btn_save_all.clicked.connect(
            self.save_all_evaluations
        )
        self.btn_save_all.setEnabled(False)

        save_layout.addWidget(
            self.btn_save_all
        )
        save_layout.addStretch()

        layout.addLayout(save_layout)

    @staticmethod
    def add_label_and_widget(
        layout: QGridLayout,
        row: int,
        label_text: str,
        widget: QWidget,
    ):
        label = QLabel(label_text)
        label.setFont(
            QFont("Segoe UI", 11, QFont.Bold)
        )
        label.setStyleSheet(
            "color: #374151;"
        )

        layout.addWidget(
            label,
            row,
            0,
            Qt.AlignRight | Qt.AlignVCenter,
        )
        layout.addWidget(
            widget,
            row,
            1,
        )

    # ========================================================
    # CHARGEMENT INITIAL
    # ========================================================

    def load_initial_data(self):
        try:
            self.school_years_data = (
                self.evaluation_service
                .get_school_years()
            )

            self.combo_school_year.clear()
            self.combo_school_year.addItem(
                "Sélectionnez une année scolaire",
                None,
            )

            for year in self.school_years_data:
                label = (
                    year.get("libelle")
                    or year.get("label")
                    or "Inconnu"
                )

                self.combo_school_year.addItem(
                    str(label),
                    year.get("id"),
                )

            self.classes_data = (
                self.evaluation_service
                .get_classes()
            )

            self.combo_classe.clear()
            self.combo_classe.addItem(
                "Sélectionnez une classe",
                None,
            )

            for classe in self.classes_data:
                self.combo_classe.addItem(
                    str(
                        classe.get(
                            "nom",
                            "Inconnu",
                        )
                    ),
                    classe.get("id"),
                )

            self.subjects_data = (
                self.evaluation_service
                .get_subjects()
            )

            self.combo_subject.clear()
            self.combo_subject.addItem(
                "Sélectionnez une matière",
                None,
            )

            for subject in self.subjects_data:
                self.combo_subject.addItem(
                    str(
                        subject.get(
                            "nom",
                            "Inconnu",
                        )
                    ),
                    subject.get("id"),
                )

            self.combo_bimestre.clear()

            for bimestre in range(1, 6):
                self.combo_bimestre.addItem(
                    f"Bimestre {bimestre}",
                    bimestre,
                )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de charger les données.\n\n"
                    + str(error)
                ),
            )

    # ========================================================
    # CHARGER LES ÉLÈVES
    # ========================================================

    def load_students(self):
        try:
            classe_id = self.combo_classe.currentData()
            subject_id = self.combo_subject.currentData()
            bimestre = self.combo_bimestre.currentData()
            school_year_id = (
                self.combo_school_year.currentData()
            )

            if not classe_id:
                QMessageBox.warning(
                    self,
                    "Attention",
                    "Veuillez sélectionner une classe.",
                )
                return

            if not subject_id:
                QMessageBox.warning(
                    self,
                    "Attention",
                    "Veuillez sélectionner une matière.",
                )
                return

            if not bimestre:
                QMessageBox.warning(
                    self,
                    "Attention",
                    "Veuillez sélectionner un bimestre.",
                )
                return

            if not school_year_id:
                QMessageBox.warning(
                    self,
                    "Attention",
                    (
                        "Veuillez sélectionner une année "
                        "scolaire."
                    ),
                )
                return

            self.students_data = (
                self.evaluation_service
                .get_students_by_class(
                    int(classe_id)
                )
            )

            if not self.students_data:
                self.evaluations_data = []
                self.table_evaluations.setRowCount(0)
                self.btn_save_all.setEnabled(False)

                QMessageBox.information(
                    self,
                    "Information",
                    "Aucun élève trouvé dans cette classe.",
                )
                return

            self.evaluations_data = (
                self.evaluation_service
                .get_evaluations(
                    classe_id=int(classe_id),
                    subject_id=int(subject_id),
                    bimestre=int(bimestre),
                    school_year_id=int(
                        school_year_id
                    ),
                )
            )

            self.populate_table()
            self.btn_save_all.setEnabled(True)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de charger les élèves.\n\n"
                    + str(error)
                ),
            )

    # ========================================================
    # TABLEAU
    # ========================================================

    def populate_table(self):
        self.table_evaluations.setRowCount(0)

        evaluations_by_student = {
            int(item.get("student_id")): item
            for item in self.evaluations_data
            if item.get("student_id") is not None
        }

        for row, student in enumerate(
            self.students_data
        ):
            self.table_evaluations.insertRow(row)

            student_id = student.get("id")
            evaluation = evaluations_by_student.get(
                int(student_id)
            )

            matricule = str(
                student.get(
                    "matricule",
                    "",
                )
                or ""
            )

            nom = str(
                student.get(
                    "nom",
                    "",
                )
                or ""
            )

            prenom = str(
                student.get(
                    "prenom",
                    "",
                )
                or ""
            )

            self.set_readonly_item(
                row,
                0,
                matricule,
            )
            self.set_readonly_item(
                row,
                1,
                f"{nom} {prenom}".strip(),
            )

            value_widget = self.create_value_widget(
                evaluation
            )
            self.table_evaluations.setCellWidget(
                row,
                2,
                value_widget,
            )

            appreciation = str(
                evaluation.get(
                    "appreciation",
                    "",
                )
                if evaluation
                else ""
            )

            self.set_readonly_item(
                row,
                3,
                appreciation,
            )

            commentaire = str(
                evaluation.get(
                    "commentaire",
                    "",
                )
                if evaluation
                else ""
            )

            commentaire_item = QTableWidgetItem(
                commentaire
            )
            self.table_evaluations.setItem(
                row,
                4,
                commentaire_item,
            )

            actions_widget = QWidget()
            actions_layout = QHBoxLayout(
                actions_widget
            )
            actions_layout.setContentsMargins(
                4,
                2,
                4,
                2,
            )

            delete_button = QPushButton(
                "🗑 Supprimer"
            )
            delete_button.clicked.connect(
                lambda checked=False,
                selected_row=row:
                self.delete_evaluation(
                    selected_row
                )
            )

            actions_layout.addWidget(
                delete_button
            )

            self.table_evaluations.setCellWidget(
                row,
                5,
                actions_widget,
            )

            self.table_evaluations.setRowHeight(
                row,
                54,
            )

    def set_readonly_item(
        self,
        row: int,
        column: int,
        text: str,
    ):
        item = QTableWidgetItem(text)
        item.setFlags(
            item.flags()
            & ~Qt.ItemIsEditable
        )
        self.table_evaluations.setItem(
            row,
            column,
            item,
        )

    def create_value_widget(
        self,
        evaluation: Optional[Dict[str, Any]],
    ) -> QWidget:
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(
            4,
            4,
            4,
            4,
        )
        layout.setSpacing(6)

        value_spin = QDoubleSpinBox()
        value_spin.setRange(0.0, 20.0)
        value_spin.setDecimals(2)
        value_spin.setSingleStep(0.25)
        value_spin.setSpecialValueText("")
        value_spin.setValue(0.0)
        value_spin.setFixedWidth(82)

        code_combo = QComboBox()
        code_combo.addItem("", None)

        for code in ("A", "B", "C", "E"):
            code_combo.addItem(code, code)

        code_combo.setFixedWidth(68)

        existing_value = (
            evaluation.get("value")
            if evaluation
            else None
        )

        existing_code = (
            evaluation.get("code")
            if evaluation
            else None
        )

        if existing_value is not None:
            value_spin.setValue(
                float(existing_value)
            )

        if existing_code:
            code_index = code_combo.findData(
                existing_code
            )

            if code_index >= 0:
                code_combo.setCurrentIndex(
                    code_index
                )

        container.setProperty(
            "evaluation_id",
            (
                evaluation.get("id")
                if evaluation
                else None
            ),
        )
        container.setProperty(
            "value_spin",
            value_spin,
        )
        container.setProperty(
            "code_combo",
            code_combo,
        )

        layout.addWidget(value_spin)
        layout.addWidget(code_combo)
        layout.addStretch()

        return container

    # ========================================================
    # ENREGISTREMENT
    # ========================================================

    def save_all_evaluations(self):
        try:
            classe_id = self.combo_classe.currentData()
            subject_id = self.combo_subject.currentData()
            bimestre = self.combo_bimestre.currentData()
            school_year_id = (
                self.combo_school_year.currentData()
            )

            if not all(
                (
                    classe_id,
                    subject_id,
                    bimestre,
                    school_year_id,
                )
            ):
                QMessageBox.warning(
                    self,
                    "Attention",
                    "Veuillez compléter tous les filtres.",
                )
                return

            saved_count = 0
            error_messages = []

            for row, student in enumerate(
                self.students_data
            ):
                value_widget = (
                    self.table_evaluations.cellWidget(
                        row,
                        2,
                    )
                )

                if value_widget is None:
                    continue

                value_spin = value_widget.property(
                    "value_spin"
                )
                code_combo = value_widget.property(
                    "code_combo"
                )
                evaluation_id = (
                    value_widget.property(
                        "evaluation_id"
                    )
                )

                commentaire_item = (
                    self.table_evaluations.item(
                        row,
                        4,
                    )
                )

                commentaire = (
                    commentaire_item.text().strip()
                    if commentaire_item
                    else ""
                )

                value = float(
                    value_spin.value()
                )
                code = code_combo.currentData()

                if code:
                    value = None
                elif value == 0:
                    value = None

                if value is None and not code:
                    continue

                payload = {
                    "student_id": int(
                        student.get("id")
                    ),
                    "classe_id": int(classe_id),
                    "subject_id": int(subject_id),
                    "school_year_id": int(
                        school_year_id
                    ),
                    "bimestre": int(bimestre),
                    "value": value,
                    "code": code,
                    "commentaire": (
                        commentaire or None
                    ),
                }

                try:
                    if evaluation_id:
                        self.evaluation_service.update_evaluation(
                            int(evaluation_id),
                            payload,
                        )
                    else:
                        self.evaluation_service.create_evaluation(
                            payload
                        )

                    saved_count += 1

                except Exception as error:
                    student_name = (
                        f"{student.get('nom', '')} "
                        f"{student.get('prenom', '')}"
                    ).strip()

                    error_messages.append(
                        f"{student_name} : {error}"
                    )

            self.show_save_result(
                saved_count,
                error_messages,
            )

            if saved_count > 0:
                self.evaluation_saved.emit()
                self.load_students()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible d'enregistrer les "
                    "évaluations.\n\n"
                    + str(error)
                ),
            )

    def show_save_result(
        self,
        saved_count: int,
        error_messages: List[str],
    ):
        if not error_messages:
            QMessageBox.information(
                self,
                "Succès",
                (
                    f"{saved_count} évaluation(s) "
                    "enregistrée(s) avec succès."
                ),
            )
            return

        details = "\n".join(
            error_messages[:8]
        )

        QMessageBox.warning(
            self,
            "Enregistrement partiel",
            (
                f"{saved_count} évaluation(s) enregistrée(s).\n"
                f"{len(error_messages)} erreur(s).\n\n"
                f"{details}"
            ),
        )

    # ========================================================
    # SUPPRESSION
    # ========================================================

    def delete_evaluation(
        self,
        row: int,
    ):
        try:
            value_widget = (
                self.table_evaluations.cellWidget(
                    row,
                    2,
                )
            )

            if value_widget is None:
                return

            evaluation_id = (
                value_widget.property(
                    "evaluation_id"
                )
            )

            if not evaluation_id:
                QMessageBox.information(
                    self,
                    "Information",
                    (
                        "Cette évaluation n'a pas encore "
                        "été enregistrée."
                    ),
                )
                return

            answer = QMessageBox.question(
                self,
                "Confirmation",
                (
                    "Voulez-vous vraiment supprimer "
                    "cette évaluation ?"
                ),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )

            if answer != QMessageBox.Yes:
                return

            self.evaluation_service.delete_evaluation(
                int(evaluation_id)
            )

            QMessageBox.information(
                self,
                "Succès",
                "Évaluation supprimée avec succès.",
            )

            self.load_students()

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                (
                    "Impossible de supprimer "
                    "l'évaluation.\n\n"
                    + str(error)
                ),
            )


