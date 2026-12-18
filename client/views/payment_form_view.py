# -*- coding: utf-8 -*-

from __future__ import annotations

from datetime import date
from typing import Any, Dict, Optional

from PySide6.QtCore import QDate, QThread, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from services.api_client import APIClient, APIClientError
from services.payment_service import PaymentService


class CreatePaymentThread(QThread):
    """Thread chargé de créer un paiement."""

    payment_created = Signal(object)
    payment_error = Signal(str)

    def __init__(
        self,
        payment_service: PaymentService,
        payment_data: Dict[str, Any],
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)

        self.payment_service = payment_service
        self.payment_data = payment_data

    def run(self):
        try:
            result = (
                self.payment_service
                .create_payment(self.payment_data)
            )

            self.payment_created.emit(result)

        except Exception as error:
            self.payment_error.emit(str(error))


class PaymentFormView(QWidget):
    """Formulaire de création d'un paiement."""

    payment_created = Signal()
    back_requested = Signal()

    def __init__(
        self,
        api_client,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)

        self.api_client = api_client
        self.payment_service = PaymentService(
            api_client
        )

        self.create_thread: Optional[
            CreatePaymentThread
        ] = None

        self.btn_retour: Optional[
            QPushButton
        ] = None

        self.btn_save: Optional[
            QPushButton
        ] = None

        self.init_ui()
        self._students_by_id = {}
        self.student_combo.currentIndexChanged.connect(
            self._on_student_changed
        )
        self.load_students()

    # ========================================================
    # INTERFACE
    # ========================================================

    def init_ui(self):
        self.setWindowTitle(
            "Nouveau paiement - ENOUMECO"
        )
        self.setMinimumSize(700, 600)

        self.setStyleSheet(
            """
            QWidget {
                background-color: #f0f0f0;
            }

            QLabel {
                color: #222;
                font-size: 13px;
            }

            QLineEdit,
            QDateEdit,
            QComboBox,
            QTextEdit,
            QDoubleSpinBox {
                padding: 8px;
                border: 1px solid #999;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                color: #222;
            }

            QComboBox:focus,
            QDateEdit:focus,
            QDoubleSpinBox:focus,
            QTextEdit:focus {
                border: 2px solid #1976D2;
            }

            QPushButton {
                background-color: #2196F3;
                color: white;
                padding: 12px 25px;
                border: none;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #1976D2;
            }

            QPushButton:disabled {
                background-color: #9E9E9E;
            }
            """
        )

        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(
            30,
            30,
            30,
            30,
        )

        title_label = QLabel(
            "💰 Nouveau paiement"
        )
        title_label.setFont(
            QFont("Arial", 20, QFont.Bold)
        )
        title_label.setStyleSheet(
            "color: #1976D2;"
        )
        layout.addWidget(title_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            "border: none;"
        )

        form_widget = QWidget()
        form_layout = QVBoxLayout(form_widget)
        form_layout.setSpacing(15)

        form = QFormLayout()
        form.setSpacing(10)

        self.student_combo = QComboBox()
        self.student_combo.setPlaceholderText(
            "Sélectionnez un élève"
        )
        form.addRow(
            "Élève *",
            self.student_combo,
        )

        self.amount_input = QDoubleSpinBox()
        self.amount_input.setRange(
            0.01,
            10000000.00,
        )
        self.amount_input.setDecimals(2)
        self.amount_input.setSingleStep(100.00)
        self.amount_input.setSuffix(" KMF")
        form.addRow(
            "Montant *",
            self.amount_input,
        )

        self.mode_combo = QComboBox()
        self.mode_combo.addItems(
            [
                "Espèces",
                "Virement",
                "Chèque",
                "Autre",
            ]
        )
        form.addRow(
            "Mode de paiement *",
            self.mode_combo,
        )

        self.date_input = QDateEdit()
        self.date_input.setCalendarPopup(True)
        self.date_input.setDate(
            QDate.currentDate()
        )
        self.date_input.setDisplayFormat(
            "yyyy-MM-dd"
        )
        form.addRow(
            "Date de paiement *",
            self.date_input,
        )

        self.period_input = QComboBox()
        self.period_input.addItem(
            "-- Aucune période --",
            None,
        )

        self.period_input.addItems(
            [
                "Septembre 2026",
                "Octobre 2026",
                "Novembre 2026",
                "Décembre 2026",
                "Janvier 2027",
                "Février 2027",
                "Mars 2027",
                "Avril 2027",
                "Mai 2027",
                "Juin 2027",
            ]
        )

        form.addRow(
            "Période",
            self.period_input,
        )

        self.reference_input = QLineEdit()
        self.reference_input.setPlaceholderText(
            "Référence facultative"
        )
        form.addRow(
            "Référence",
            self.reference_input,
        )

        self.notes_input = QTextEdit()
        self.notes_input.setPlaceholderText(
            "Observations éventuelles..."
        )
        self.notes_input.setMaximumHeight(100)
        form.addRow(
            "Observations",
            self.notes_input,
        )

        form_layout.addLayout(form)
        form_layout.addStretch()

        scroll.setWidget(form_widget)
        layout.addWidget(scroll)

        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        self.btn_retour = QPushButton(
            "← Retour"
        )
        self.btn_retour.setStyleSheet(
            """
            QPushButton {
                background-color: #616161;
                color: white;
            }

            QPushButton:hover {
                background-color: #424242;
            }
            """
        )
        self.btn_retour.clicked.connect(
            self.back_requested.emit
        )

        self.btn_save = QPushButton(
            "💾 Enregistrer le paiement"
        )
        self.btn_save.clicked.connect(
            self.on_save
        )

        button_layout.addWidget(
            self.btn_retour
        )
        button_layout.addWidget(
            self.btn_save
        )
        button_layout.addStretch()

        layout.addLayout(button_layout)

    # ========================================================
    # ÉLÈVES
    # ========================================================

    def load_students(self):
        self.student_combo.clear()
        self._students_by_id = {}
        self.student_combo.addItem(
            "-- Sélectionner un élève --",
            None,
        )

        try:
            students = (
                self.payment_service
                .get_all_students()
            )

            for student in students:
                student_id = student.get("id")

                if not student_id:
                    continue
                self._students_by_id[int(student_id)] = student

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

                full_name = (
                    f"{nom} {prenom}"
                ).strip()

                if matricule:
                    display = (
                        f"{matricule} - {full_name}"
                    )
                else:
                    display = full_name

                self.student_combo.addItem(
                    display,
                    int(student_id),
                )

        except Exception as error:
            QMessageBox.warning(
                self,
                "Attention",
                (
                    "Impossible de charger les élèves.\n\n"
                    + str(error)
                ),
            )

    # ========================================================
    # VALIDATION
    # ========================================================

    def _get_ecolage_rules(self):
        if not hasattr(self, "_ecolage_rules"):
            self._ecolage_rules = None
        if self._ecolage_rules is None:
            try:
                reponse = self.api_client.request(
                    "GET",
                    "/api/ecolage/rules",
                )
                self._ecolage_rules = reponse or []
            except Exception:
                self._ecolage_rules = []
        return self._ecolage_rules

    def _on_student_changed(self):
        student_id = self.student_combo.currentData()
        if not student_id:
            return
        student = self._students_by_id.get(int(student_id))
        if not student:
            return
        classe_id = student.get("classe_id")
        mode = student.get("mode_paiement") or "Normal"
        rules = self._get_ecolage_rules()
        montant = None
        for r in rules:
            if (
                r.get("classe_id") == classe_id
                and r.get("mode_paiement") == mode
            ):
                montant = r.get("montant")
                break
        if montant is None:
            for r in rules:
                if (
                    r.get("classe_id") == classe_id
                    and r.get("mode_paiement") == "Normal"
                ):
                    montant = r.get("montant")
                    break
        if montant is None:
            montant = 0
        total = float(student.get("ecolage_final") or 0)
        self.amount_input.setValue(total)


    def build_payment_data(
        self,
    ) -> Dict[str, Any]:
        student_id = (
            self.student_combo.currentData()
        )

        if not student_id:
            raise ValueError(
                "Veuillez sélectionner un élève."
            )

        amount = self.amount_input.value()

        if amount <= 0:
            raise ValueError(
                "Veuillez entrer un montant valide."
            )

        payment_method = (
            self.mode_combo.currentText()
            .strip()
        )

        if not payment_method:
            raise ValueError(
                "Veuillez sélectionner un mode "
                "de paiement."
            )

        payment_date = (
            self.date_input
            .date()
            .toString("yyyy-MM-dd")
        )

        period = (
            self.period_input.currentData()
        )

        if period is None:
            period_text = (
                self.period_input.currentText()
                .strip()
            )

            period = (
                period_text
                if period_text
                != "-- Aucune période --"
                else None
            )

        reference = (
            self.reference_input
            .text()
            .strip()
            or None
        )

        description = (
            self.notes_input
            .toPlainText()
            .strip()
            or None
        )

        return {
            "student_id": int(student_id),
            "amount": f"{amount:.2f}",
            "payment_method": payment_method,
            "payment_date": payment_date,
            "period": period,
            "reference": reference,
            "description": description,
        }

    # ========================================================
    # ENREGISTREMENT
    # ========================================================

    def on_save(self):
        try:
            payment_data = (
                self.build_payment_data()
            )

        except ValueError as error:
            QMessageBox.warning(
                self,
                "Données invalides",
                str(error),
            )
            return

        self.set_saving_state(True)

        self.create_thread = CreatePaymentThread(
            self.payment_service,
            payment_data,
            self,
        )

        self.create_thread.payment_created.connect(
            self.on_create_finished
        )
        self.create_thread.payment_error.connect(
            self.on_create_error
        )
        self.create_thread.finished.connect(
            self.on_thread_finished
        )

        self.create_thread.start()

    def set_saving_state(
        self,
        saving: bool,
    ):
        if self.btn_save is not None:
            self.btn_save.setEnabled(
                not saving
            )
            self.btn_save.setText(
                "Enregistrement..."
                if saving
                else "💾 Enregistrer le paiement"
            )

        if self.btn_retour is not None:
            self.btn_retour.setEnabled(
                not saving
            )

        self.student_combo.setEnabled(
            not saving
        )
        self.amount_input.setEnabled(
            not saving
        )
        self.mode_combo.setEnabled(
            not saving
        )
        self.date_input.setEnabled(
            not saving
        )
        self.period_input.setEnabled(
            not saving
        )
        self.reference_input.setEnabled(
            not saving
        )
        self.notes_input.setEnabled(
            not saving
        )

    def on_create_finished(
        self,
        payment: Any,
    ):
        self.set_saving_state(False)

        if not isinstance(payment, dict):
            QMessageBox.information(
                self,
                "Succès",
                "Paiement enregistré avec succès.",
            )
            self.payment_created.emit()
            return

        reference = payment.get(
            "reference",
            "Non définie",
        )

        amount = payment.get(
            "amount",
            self.amount_input.value(),
        )

        try:
            amount_text = (
                f"{float(amount):,.2f} KMF"
            )
        except (TypeError, ValueError):
            amount_text = (
                f"{amount} KMF"
            )

        QMessageBox.information(
            self,
            "Succès",
            (
                "Paiement enregistré avec succès !\n\n"
                f"Référence : {reference}\n"
                f"Montant : {amount_text}"
            ),
        )

        self.payment_created.emit()

    def on_create_error(
        self,
        error_message: str,
    ):
        self.set_saving_state(False)

        QMessageBox.critical(
            self,
            "Erreur",
            (
                "Impossible d'enregistrer le paiement.\n\n"
                + error_message
            ),
        )

    def on_thread_finished(self):
        """
        Libère la référence vers le thread après sa fin.
        """

        if self.create_thread is not None:
            self.create_thread.deleteLater()
            self.create_thread = None

    # ========================================================
    # NETTOYAGE
    # ========================================================

    def closeEvent(self, event):
        if (
            self.create_thread is not None
            and self.create_thread.isRunning()
        ):
            self.create_thread.requestInterruption()
            self.create_thread.wait(2000)

        event.accept()


