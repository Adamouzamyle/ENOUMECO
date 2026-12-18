# -*- coding: utf-8 -*-
"""Boîte de dialogue : sélection d'élèves d'une même classe/année,
génération et aperçu des bulletins, export PDF groupé."""

import tempfile
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QCheckBox,
    QPushButton,
    QMessageBox,
    QScrollArea,
    QWidget,
    QFileDialog,
    QProgressDialog,
)

from views.bulletin_view import BulletinView


class BulletinsMultiplesDialog(QDialog):
    def __init__(self, api_client, students, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.students = students
        self.setWindowTitle("Bulletins multiples")
        self.resize(560, 680)
        self._cases = []
        self._pdfs = []
        self._dossier = None
        self._init_ui()
        self._remplir_groupes()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        layout.addWidget(QLabel("Classe / année scolaire :"))
        self.combo_groupes = QComboBox()
        self.combo_groupes.currentIndexChanged.connect(
            self._afficher_groupe
        )
        layout.addWidget(self.combo_groupes)

        layout.addWidget(QLabel("Bimestre :"))
        self.combo_bimestre = QComboBox()
        self.combo_bimestre.addItems(["Bimestre 1", "Bimestre 2"])
        layout.addWidget(self.combo_bimestre)

        layout.addWidget(QLabel("Élèves de la classe :"))
        self.zone_cases = QWidget()
        self.layout_cases = QVBoxLayout(self.zone_cases)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.zone_cases)
        layout.addWidget(scroll)

        boutons = QHBoxLayout()
        self.btn_tout = QPushButton("Tout cocher")
        self.btn_aucun = QPushButton("Tout décocher")
        self.btn_tout.clicked.connect(lambda: self._cocher_tout(True))
        self.btn_aucun.clicked.connect(lambda: self._cocher_tout(False))
        boutons.addWidget(self.btn_tout)
        boutons.addWidget(self.btn_aucun)
        layout.addLayout(boutons)

        self.btn_apercu = QPushButton("Générer les aperçus")
        self.btn_apercu.clicked.connect(self._generer_apercus)
        layout.addWidget(self.btn_apercu)

        self.btn_export = QPushButton("Exporter tout en PDF")
        self.btn_export.clicked.connect(self._exporter_tout)
        layout.addWidget(self.btn_export)

        self.btn_ouvrir = QPushButton("Ouvrir le dossier")
        self.btn_ouvrir.setEnabled(False)
        self.btn_ouvrir.clicked.connect(self._ouvrir_dossier)
        layout.addWidget(self.btn_ouvrir)

    @staticmethod
    def _classe_nom(student):
        classe = student.get("classe")
        if isinstance(classe, dict):
            return str(classe.get("nom", "") or "")
        if isinstance(classe, str):
            return classe
        return str(student.get("classe_nom", "") or "")

    @staticmethod
    def _annee_nom(student):
        annee = student.get("annee") or student.get("school_year")
        if isinstance(annee, dict):
            return str(
                annee.get("libelle")
                or annee.get("nom")
                or ""
            )
        return str(annee or "")

    def _remplir_groupes(self):
        self.groupes = {}
        for s in self.students:
            cle = (
                f"{self._classe_nom(s)} — "
                f"{self._annee_nom(s)}"
            )
            self.groupes.setdefault(cle, []).append(s)
        self.combo_groupes.blockSignals(True)
        self.combo_groupes.clear()
        for cle in sorted(self.groupes):
            self.combo_groupes.addItem(cle)
        self.combo_groupes.blockSignals(False)
        self._afficher_groupe()

    def _eleves_groupe_courant(self):
        return self.groupes.get(
            self.combo_groupes.currentText(), []
        )

    def _afficher_groupe(self):
        while self.layout_cases.count():
            item = self.layout_cases.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()
        self._cases = []
        for s in self._eleves_groupe_courant():
            cb = QCheckBox(
                f"{s.get('nom', '')} {s.get('prenom', '')}"
                f" — {s.get('matricule', '')}"
            )
            self._cases.append((cb, s))
            self.layout_cases.addWidget(cb)
        self.layout_cases.addStretch()

    def _cocher_tout(self, etat):
        for cb, _ in self._cases:
            cb.setChecked(etat)

    def _eleves_coches(self):
        return [
            s for cb, s in self._cases if cb.isChecked()
        ]

    def _generer_pour(self, student, dossier):
        eleve_id = str(student.get("id", ""))
        vue = BulletinView(
            self.api_client,
            eleve_id=eleve_id,
            eleve_nom=str(student.get("nom", "")),
            eleve_prenom=str(student.get("prenom", "")),
        )
        # Reproduire exactement le flux du bouton "Bulletin"
        # (cf. main.py / ouvrir_bulletin_pour_eleve) :
        vue.eleve_id = eleve_id
        vue.eleve_nom = str(student.get("nom", ""))
        vue.eleve_prenom = str(student.get("prenom", ""))
        vue.student_data = student
        vue.load_data()
        vue.charger_matieres_classe()
        vue.combo_bimestre_bulletin.setCurrentText(
            self.combo_bimestre.currentText()
        )
        nom = "".join(
            c for c in str(student.get("nom", ""))
            if c.isalnum() or c in "-_ "
        ).strip()
        prenom = "".join(
            c for c in str(student.get("prenom", ""))
            if c.isalnum() or c in "-_ "
        ).strip()
        fichier = (
            f"Bulletin_{nom}_{prenom}.pdf"
            .replace(" ", "_")
        )
        chemin = str(Path(dossier) / fichier)
        resultat = vue.exporter_pdf_vers(chemin)
        vue.deleteLater()
        return resultat

    def _generer_apercus(self):
        """Génère UN SEUL PDF contenant tous les bulletins sélectionnés
        (un bulletin par page), avec la mise en page exacte du bulletin
        individuel (mêmes colonnes, mêmes QR codes)."""
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        from PySide6.QtWidgets import QProgressDialog

        eleves = self._eleves_coches()
        if not eleves:
            QMessageBox.information(
                self, "Information",
                "Cochez au moins un élève.",
            )
            return

        try:
            from pypdf import PdfWriter
        except ImportError:
            QMessageBox.warning(
                self, "Dépendance manquante",
                "Le module 'pypdf' est requis pour fusionner les "
                "bulletins.\n\nInstallez-le avec :\n"
                "pip install pypdf",
            )
            return

        self._dossier = tempfile.mkdtemp(
            prefix="bulletins_apercu_"
        )
        chemin_final = str(
            Path(self._dossier) / "apercu_bulletins.pdf"
        )

        pdfs_individuels = []
        erreurs = []
        progression = QProgressDialog(
            "Génération des bulletins…",
            None, 0, len(eleves), self,
        )
        progression.setWindowModality(Qt.WindowModal)

        for i, student in enumerate(eleves, 1):
            progression.setValue(i - 1)
            try:
                chemin = self._generer_pour(student, self._dossier)
                if chemin:
                    pdfs_individuels.append(chemin)
                else:
                    erreurs.append(
                        f"{student.get('nom', '')} "
                        f"{student.get('prenom', '')}"
                    )
            except Exception as e:
                erreurs.append(
                    f"{student.get('nom', '')} "
                    f"{student.get('prenom', '')} : {e}"
                )

        progression.setValue(len(eleves))

        if not pdfs_individuels:
            QMessageBox.warning(
                self, "Aucun bulletin",
                "Aucun bulletin n'a pu être généré.",
            )
            return

        # Fusion : un seul PDF, les bulletins se suivent page par page
        fusion = PdfWriter()
        for chemin in pdfs_individuels:
            try:
                from pypdf import PdfReader
                lecteur = PdfReader(chemin)
                for page in lecteur.pages:
                    fusion.add_page(page)
            except Exception as e:
                erreurs.append(f"Fusion : {e}")

        with open(chemin_final, "wb") as f:
            fusion.write(f)

        self._pdfs = [chemin_final]
        self.btn_ouvrir.setEnabled(True)
        QDesktopServices.openUrl(
            QUrl.fromLocalFile(chemin_final)
        )

        message = (
            f"{len(pdfs_individuels)} bulletin(s) fusionnés dans un "
            "seul PDF.\n"
            "Chaque bulletin conserve sa mise en page exacte "
            "(colonnes, QR codes).\n"
            "Imprimez tout avec Ctrl+P."
        )
        if erreurs:
            message += "\n\nBulletins non générés :\n" + "\n".join(erreurs)
        QMessageBox.information(
            self, "Aperçus générés", message
        )

    def _exporter_tout(self):
        eleves = self._eleves_coches()
        if not eleves:
            QMessageBox.information(
                self, "Information",
                "Cochez au moins un élève.",
            )
            return
        dossier = QFileDialog.getExistingDirectory(
            self, "Choisir le dossier d'export"
        )
        if not dossier:
            return
        self._dossier = dossier
        self._pdfs = []
        erreurs = []
        progression = QProgressDialog(
            "Export des bulletins…",
            None, 0, len(eleves), self,
        )
        progression.setWindowModality(Qt.WindowModal)
        for i, s in enumerate(eleves, 1):
            progression.setValue(i - 1)
            try:
                chemin = self._generer_pour(s, dossier)
                if chemin:
                    self._pdfs.append(chemin)
                else:
                    erreurs.append(
                        f"{s.get('nom', '')} "
                        f"{s.get('prenom', '')}"
                    )
            except Exception as e:
                erreurs.append(
                    f"{s.get('nom', '')} "
                    f"{s.get('prenom', '')} : {e}"
                )
        progression.setValue(len(eleves))
        self.btn_ouvrir.setEnabled(bool(self._pdfs))
        if erreurs:
            QMessageBox.warning(
                self, "Erreurs",
                "Bulletins non générés :\n"
                + "\n".join(erreurs),
            )
        else:
            QMessageBox.information(
                self, "Export terminé",
                f"{len(self._pdfs)} PDF générés dans :\n{dossier}",
            )

    def _ouvrir_dossier(self):
        if self._dossier:
            QDesktopServices.openUrl(
                QUrl.fromLocalFile(self._dossier)
            )



