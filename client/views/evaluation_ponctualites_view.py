# -*- coding: utf-8 -*-

from datetime import datetime
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class EvaluationPonctualitesView(QWidget):
    back_requested = Signal()

    def __init__(
        self, api_client, parent=None
    ):
        super().__init__(parent)
        self.api_client = (
            api_client
        )
        self.records = []

        layout = QVBoxLayout(self)

        titre = QLabel(
            "Evaluation des"
            " Ponctualites"
        )
        titre.setStyleSheet(
            "font-weight: bold;"
            " font-size: 16px;"
        )
        layout.addWidget(titre)

        btn_retour = QPushButton(
            "Retour"
        )
        btn_retour.clicked.connect(
            self.back_requested.emit
        )
        layout.addWidget(btn_retour)

        filtre_frame = QFrame()
        filtre = QHBoxLayout(
            filtre_frame
        )
        self.filtre_date_active = (
            QCheckBox(
                "Filtrer par date"
            )
        )
        self.filtre_date = QDateEdit()
        self.filtre_date.setCalendarPopup(
            True
        )
        self.filtre_date.setDate(
            datetime.now().date()
        )
        self.filtre_matricule = (
            QLineEdit()
        )
        self.filtre_matricule.setPlaceholderText(
            "Matricule (vide = tous)"
        )
        btn_filtrer = QPushButton(
            "Filtrer"
        )
        btn_filtrer.clicked.connect(
            self.charger_evaluations
        )
        btn_tout = QPushButton(
            "Tout afficher"
        )
        btn_tout.clicked.connect(
            self.reinitialiser_filtres
        )
        filtre.addWidget(
            self.filtre_date_active
        )
        filtre.addWidget(
            self.filtre_date
        )
        filtre.addWidget(
            QLabel("Matricule :")
        )
        filtre.addWidget(
            self.filtre_matricule
        )
        filtre.addWidget(btn_filtrer)
        filtre.addWidget(btn_tout)
        self.case_absence_justifiee = (
            QCheckBox(
                "Absence Justifiee"
            )
        )
        filtre.addWidget(
            self.case_absence_justifiee
        )
        self.btn_valider_absence = (
            QPushButton("Valider")
        )
        self.btn_valider_absence.clicked.connect(
            self.valider_absence_justifiee
        )
        filtre.addWidget(
            self.btn_valider_absence
        )
        layout.addWidget(
            filtre_frame
        )

        titre_evals = QLabel(
            "Evaluations"
            " enregistrees"
        )
        titre_evals.setStyleSheet(
            "font-weight: bold;"
        )
        layout.addWidget(titre_evals)

        self.table_evals = (
            QTableWidget()
        )
        self.table_evals.setColumnCount(
            13
        )
        self.table_evals.setHorizontalHeaderLabels(
            [
                "Matricule",
                "Nom et Prenom",
                "Fonction",
                "Date",
                "Jour",
                "Heure Entree",
                "Heure Sortie",
                "Salaire Base",
                "Retenu/min",
                "Retenu Absence",
                "Retenu Retard",
                "Salaire Net",
                "Cumulation",
            ]
        )
        self.table_evals.setSelectionBehavior(
            QAbstractItemView
            .SelectRows
        )
        self.table_evals.setSelectionMode(
            QAbstractItemView
            .SingleSelection
        )
        self.table_evals.setEditTriggers(
            QAbstractItemView
            .DoubleClicked
            | QAbstractItemView
            .EditKeyPressed
        )
        entete = (
            self.table_evals
            .horizontalHeader()
        )
        entete.setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(
            self.table_evals
        )

        boutons = QHBoxLayout()
        self.btn_modifier = (
            QPushButton("Modifier")
        )
        self.btn_modifier.clicked.connect(
            self.modifier
        )
        self.btn_enregistrer = (
            QPushButton(
                "Enregistrer"
            )
        )
        self.btn_enregistrer.clicked.connect(
            self.enregistrer
        )
        self.btn_supprimer = (
            QPushButton(
                "Supprimer"
            )
        )
        self.btn_supprimer.clicked.connect(
            self.supprimer
        )
        boutons.addWidget(
            self.btn_modifier
        )
        boutons.addWidget(
            self.btn_enregistrer
        )
        boutons.addWidget(
            self.btn_supprimer
        )
        self.btn_export_pdf = (
            QPushButton(
                "\U0001F4C4 Exporter en PDF"
            )
        )
        self.btn_export_pdf.clicked.connect(
            self.exporter_pdf
        )
        self.btn_export_excel = (
            QPushButton(
                "\U0001F4CA Exporter en Excel"
            )
        )
        self.btn_export_excel.clicked.connect(
            self.exporter_excel
        )
        boutons.addWidget(
            self.btn_export_pdf
        )
        boutons.addWidget(
            self.btn_export_excel
        )
        boutons.addStretch()
        layout.addLayout(boutons)

        self.timer = QTimer(self)
        self.timer.setInterval(
            5000
        )
        self.timer.timeout.connect(
            self.
            synchroniser_silencieuse
        )
        self.timer.start()
        self.charger_evaluations()

    def exporter_pdf(
        self
    ):
        from PySide6.QtWidgets import (
            QFileDialog,
        )
        from PySide6.QtPrintSupport import (
            QPrinter,
        )
        from PySide6.QtGui import (
            QTextDocument,
            QPageLayout,
            QPageSize,
        )
        lignes = (
            self.table_evals.rowCount()
        )
        colonnes = (
            self.table_evals.columnCount()
        )
        if lignes == 0:
            QMessageBox.warning(
                self,
                "Export PDF",
                "Aucune donnee a"
                " exporter.",
            )
            return
        chemin, _ = (
            QFileDialog.getSaveFileName(
                self,
                "Exporter en PDF",
                "rapport_evaluation.pdf",
                "PDF (*.pdf)",
            )
        )
        if not chemin:
            return
        entetes = []
        for j in range(colonnes):
            item = (
                self.table_evals
                .horizontalHeaderItem(j)
            )
            entetes.append(
                item.text()
                if item else ""
            )
        html = (
            "<html><body>"
            "<p style='text-align:center;'>"
            "<span style='border:2pt solid black;"
            " padding:6px 18px;"
            " font-size:18pt;"
            " font-weight:bold;'>"
            "Rapport d'Evaluation"
            "</span></p>"
            "<table border='1'"
            " cellspacing='0'"
            " cellpadding='3'"
            " width='100%'>"
            "<tr>"
        )
        for e in entetes:
            html += (
                "<th>" + e + "</th>"
            )
        html += "</tr>"
        for i in range(lignes):
            html += "<tr>"
            for j in range(colonnes):
                item = (
                    self.table_evals.item(
                        i, j
                    )
                )
                valeur = (
                    item.text()
                    if item else ""
                )
                html += (
                    "<td>"
                    + valeur
                    + "</td>"
                )
            html += "</tr>"
        html += (
            "</table></body></html>"
        )
        printer = QPrinter(
            QPrinter.HighResolution
        )
        printer.setOutputFormat(
            QPrinter.PdfFormat
        )
        printer.setPageSize(
            QPageSize(QPageSize.A4)
        )
        printer.setPageOrientation(
            QPageLayout.Landscape
        )
        printer.setOutputFileName(
            chemin
        )
        document = QTextDocument()
        document.setHtml(html)
        document.print_(printer)
        QMessageBox.information(
            self,
            "Export PDF",
            "PDF exporte :\n"
            + chemin,
        )

    def exporter_excel(
        self
    ):
        from PySide6.QtWidgets import (
            QFileDialog,
        )
        from openpyxl import Workbook
        from openpyxl.utils import (
            get_column_letter,
        )
        from openpyxl.styles import (
            Font,
            Alignment,
            Border,
            Side,
        )
        lignes = (
            self.table_evals.rowCount()
        )
        colonnes = (
            self.table_evals.columnCount()
        )
        if lignes == 0:
            QMessageBox.warning(
                self,
                "Export Excel",
                "Aucune donnee a"
                " exporter.",
            )
            return
        chemin, _ = (
            QFileDialog.getSaveFileName(
                self,
                "Exporter en Excel",
                "rapport_evaluation.xlsx",
                "Excel (*.xlsx)",
            )
        )
        if not chemin:
            return
        wb = Workbook()
        ws = wb.active
        ws.title = (
            "Rapport Evaluation"
        )
        ws.page_setup.orientation = (
            "landscape"
        )
        ws.page_setup.paperSize = 9
        derniere = get_column_letter(
            colonnes
        )
        ws.merge_cells(
            "A1:" + derniere + "1"
        )
        cellule = ws["A1"]
        cellule.value = (
            "Rapport d'Evaluation"
        )
        cellule.font = Font(
            bold=True, size=18
        )
        cellule.alignment = Alignment(
            horizontal="center",
            vertical="center",
        )
        bordure = Border(
            left=Side(style="medium"),
            right=Side(style="medium"),
            top=Side(style="medium"),
            bottom=Side(style="medium"),
        )
        cellule.border = bordure
        ws.row_dimensions[1].height = 30
        entetes = []
        for j in range(colonnes):
            item = (
                self.table_evals
                .horizontalHeaderItem(j)
            )
            entetes.append(
                item.text()
                if item else ""
            )
        ws.append(entetes)
        for i in range(lignes):
            ligne = []
            for j in range(colonnes):
                item = (
                    self.table_evals.item(
                        i, j
                    )
                )
                ligne.append(
                    item.text()
                    if item else ""
                )
            ws.append(ligne)
        for j in range(1, colonnes + 1):
            ws.column_dimensions[
                get_column_letter(j)
            ].width = 16
        wb.save(chemin)
        QMessageBox.information(
            self,
            "Export Excel",
            "Excel exporte :\n"
            + chemin,
        )

    def synchroniser_silencieuse(self):
        if not hasattr(self, "_intervalle_sync"):
            self._intervalle_sync = self.timer.interval()
        try:
            reponse = self.api_client.request(
                "POST",
                "/api/sync-zkteco-direct",
                authenticated=True,
            )
        except Exception:
            return
        hors_ligne = (
            isinstance(reponse, dict)
            and reponse.get("terminal_en_ligne") is False
        )
        if hors_ligne:
            if self.timer.interval() != 300000:
                self.timer.setInterval(300000)
            return
        if self.timer.interval() != self._intervalle_sync:
            self.timer.setInterval(self._intervalle_sync)
        self.charger_evaluations()

    def _jour_nom(
        self, date_str
    ):
        try:
            d = datetime.strptime(
                date_str[:10],
                "%Y-%m-%d",
            )
            return [
                "lundi", "mardi",
                "mercredi", "jeudi",
                "vendredi", "samedi",
                "dimanche",
            ][d.weekday()]
        except Exception:
            return ""

    @staticmethod
    def _date_affichee(date_str):
        texte = str(date_str or "").strip()
        try:
            return datetime.strptime(texte[:10], "%Y-%m-%d").strftime("%d-%m-%Y")
        except Exception:
            return texte

    def charger_evaluations(
        self,
    ):
        if (
            self.table_evals.state()
            == QAbstractItemView
            .EditingState
        ):
            return
        url = (
            "/api/evaluations-"
            "ponctualites"
        )
        params = []
        if (
            self.filtre_date_active
            .isChecked()
        ):
            params.append(
                "date="
                + self.filtre_date
                .date().toString(
                    "yyyy-MM-dd"
                )
            )
        matricule = (
            self.filtre_matricule
            .text().strip()
        )
        if matricule:
            params.append(
                "matricule="
                + matricule
            )
        if params:
            url += (
                "?"
                + "&".join(params)
            )
        try:
            data = (
                self.api_client.request(
                    "GET",
                    url,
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
        self.records = list(
            data or []
        )
        self.table_evals.setRowCount(
            len(self.records)
        )
        for ligne, record in enumerate(
            self.records
        ):
            date_str = record.get(
                "date", ""
            )
            jour = (
                self._jour_nom(
                    date_str
                )
            )
            heure_entree = (
                record.get(
                    "heure_entree_"
                    + jour, ""
                )
                or ""
            )
            heure_sortie = (
                record.get(
                    "heure_sortie_"
                    + jour, ""
                )
                or ""
            )
            valeurs = [
                record.get(
                    "matricule", ""
                ),
                record.get(
                    "nom_prenom", ""
                ),
                record.get(
                    "fonction", ""
                ),
                self._date_affichee(date_str),
                jour,
                heure_entree,
                heure_sortie,
                str(
                    record.get(
                        "salaire_base",
                        0,
                    )
                ),
                str(
                    record.get(
                        "retenu_minute_heure",
                        0,
                    )
                ),
                str(
                    record.get(
                        "retenu_absence",
                        0,
                    )
                ),
                str(
                    record.get(
                        "retenu_retard",
                        0,
                    )
                ),
                str(
                    record.get(
                        "salaire_net",
                        0,
                    )
                ),
                str(
                    record.get(
                        "cumulation_totale",
                        0,
                    )
                ),
            ]
            if record.get(
                "absence_justifiee"
            ):
                valeurs[5] = "\u2713"
                valeurs[6] = "\u2713"
                valeurs[9] = "Nul"
            for colonne, valeur in enumerate(
                valeurs
            ):
                item = QTableWidgetItem(
                    valeur
                )
                if colonne in (
                    0, 3, 4
                ):
                    item.setFlags(
                        item.flags()
                        & ~Qt.ItemIsEditable
                    )
                self.table_evals.setItem(
                    ligne,
                    colonne,
                    item,
                )
        matricule_filtre = (
            self.filtre_matricule
            .text().strip()
        )
        if (
            matricule_filtre
            and self.records
        ):
            total_retard = sum(
                float(
                    r.get(
                        "retenu_retard"
                    )
                    or 0
                )
                for r in self.records
            )
            salaire_base = float(
                self.records[0]
                .get(
                    "salaire_base"
                )
                or 0
            )
            total_net = (
                salaire_base
                - total_retard
            )
            total_row = len(
                self.records
            )
            self.table_evals.insertRow(
                total_row
            )
            total_valeurs = [
                "TOTAL", "", "",
                "", "", "", "",
                str(salaire_base),
                "", "",
                str(total_retard),
                str(total_net),
                "",
            ]
            from PySide6.QtGui import (
                QColor,
            )
            for colonne, valeur in enumerate(
                total_valeurs
            ):
                item = QTableWidgetItem(
                    valeur
                )
                item.setFlags(
                    item.flags()
                    & ~Qt.ItemIsEditable
                )
                if colonne == 10:
                    item.setForeground(
                        QColor("#008000")
                    )
                if colonne == 11:
                    item.setForeground(
                        QColor("#FF0000")
                    )
                self.table_evals.setItem(
                    total_row,
                    colonne,
                    item,
                )

    def valider_absence_justifiee(
        self
    ):
        if not (
            self.case_absence_justifiee
            .isChecked()
        ):
            QMessageBox.warning(
                self,
                "Validation",
                "Cochez la case"
                " Absence Justifiee.",
            )
            return
        matricule = (
            self.filtre_matricule
            .text().strip()
        )
        if not matricule:
            QMessageBox.warning(
                self,
                "Validation",
                "Saisissez le matricule.",
            )
            return
        date_str = (
            self.filtre_date.date()
            .toString("yyyy-MM-dd")
        )
        cible = None
        for r in self.records:
            if (
                str(r.get("matricule", ""))
                .strip() == matricule
                and str(r.get("date", ""))[:10]
                == date_str
            ):
                cible = r
                break
        if not cible:
            QMessageBox.warning(
                self,
                "Validation",
                "Aucune evaluation trouvee"
                " pour ce matricule et"
                " cette date.",
            )
            return
        try:
            self.api_client.request(
                "PATCH",
                "/api/evaluations-ponctualites/"
                + str(cible["id"])
                + "/absence-justifiee",
                json={
                    "absence_justifiee": True
                },
                authenticated=True,
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Validation",
                str(error),
            )
            return
        self.charger_evaluations()
        QMessageBox.information(
            self,
            "Validation",
            "Absence justifiee enregistree."
            "\nHeures marquees et"
            " retenu absence = Nul.",
        )

    def _ligne_selectionnee(
        self,
    ):
        ligne = (
            self.table_evals
            .currentRow()
        )
        if ligne < 0:
            QMessageBox.warning(
                self,
                "Selection requise",
                "Veuillez selectionner"
                " une evaluation.",
            )
            return None, None
        if ligne >= len(
            self.records
        ):
            return None, None
        return ligne, (
            self.records[ligne]
        )

    def _payload_depuis_ligne(
        self, record
    ):
        ligne = (
            self.table_evals
            .currentRow()
        )
        payload = dict(record)
        payload.pop("id", None)
        colonnes = {
            1: "nom_prenom",
            2: "fonction",
            7: "salaire_base",
            8: "retenu_minute_heure",
            9: "retenu_absence",
            10: "retenu_retard",
            11: "salaire_net",
            12: "cumulation_totale",
        }
        for colonne, cle in colonnes.items(
        ):
            item = (
                self.table_evals.item(
                    ligne, colonne
                )
            )
            valeur = (
                item.text().strip()
                if item else ""
            )
            if cle in (
                "salaire_base",
                "retenu_minute_heure",
                "retenu_absence",
                "retenu_retard",
                "salaire_net",
                "cumulation_totale",
            ):
                try:
                    valeur = float(
                        valeur or 0
                    )
                except ValueError:
                    valeur = 0
            payload[cle] = valeur
        jour = self._jour_nom(
            record.get(
                "date", ""
            )
        )
        for colonne, cle in (
            (5, "heure_entree_"),
            (6, "heure_sortie_"),
        ):
            item = (
                self.table_evals.item(
                    ligne,
                    colonne,
                )
            )
            valeur = (
                item.text().strip()
                if item else ""
            )
            payload[
                cle + jour
            ] = valeur or None
        return payload

    def modifier(self):
        ligne, record = (
            self._ligne_selectionnee()
        )
        if record is None:
            return
        self.table_evals.setCurrentCell(
            ligne, 1
        )
        self.table_evals.editItem(
            self.table_evals.item(
                ligne, 1
            )
        )

    def enregistrer(self):
        ligne, record = (
            self._ligne_selectionnee()
        )
        if record is None:
            return
        evaluation_id = record.get(
            "id"
        )
        if not evaluation_id:
            QMessageBox.warning(
                self,
                "Enregistrement",
                "Identifiant"
                " introuvable.",
            )
            return
        payload = (
            self._payload_depuis_ligne(
                record
            )
        )
        try:
            self.api_client.request(
                "PUT",
                "/api/evaluations-ponctualites/"
                + str(evaluation_id),
                authenticated=True,
                json=payload,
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
            "Evaluation"
            " enregistree.",
        )
        self.charger_evaluations()

    def supprimer(self):
        ligne, record = (
            self._ligne_selectionnee()
        )
        if record is None:
            return
        evaluation_id = record.get(
            "id"
        )
        if not evaluation_id:
            QMessageBox.warning(
                self,
                "Suppression",
                "Identifiant"
                " introuvable.",
            )
            return
        reponse = (
            QMessageBox.question(
                self,
                "Confirmation",
                "Supprimer cette"
                " evaluation ?",
            )
        )
        if reponse != (
            QMessageBox.Yes
        ):
            return
        try:
            self.api_client.request(
                "DELETE",
                "/api/evaluations-ponctualites/"
                + str(evaluation_id),
                authenticated=True,
            )
        except Exception as error:
            QMessageBox.warning(
                self,
                "Suppression",
                str(error),
            )
            return
        QMessageBox.information(
            self,
            "Succes",
            "Evaluation"
            " supprimee.",
        )
        self.charger_evaluations()

    def reinitialiser_filtres(
        self,
    ):
        self.filtre_date_active.setChecked(
            False
        )
        self.filtre_matricule.clear()
        self.charger_evaluations()



