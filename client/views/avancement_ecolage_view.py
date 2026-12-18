# -*- coding: utf-8 -*-

from __future__ import annotations

from typing import Any, Dict, List, Optional

from PySide6.QtCore import Qt, QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDateEdit, QDoubleSpinBox, QFormLayout,
    QFrame, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from PySide6.QtGui import QColor

MOIS = [
    "Septembre", "Octobre", "Novembre", "Decembre",
    "Janvier", "Fevrier", "Mars", "Avril", "Mai",
]


class AvancementEcolageView(QWidget):
    """Gestion de l'avancement d'ecolage."""

    back_requested = Signal()

    def __init__(self, api_client, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self._eleve_courant = None
        self._paiements = []
        self._eleves_dict = {}
        self._construire_ui()
        self._recharger_table()

    def _construire_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        entete = QHBoxLayout()
        btn_retour = QPushButton("< Retour")
        btn_retour.clicked.connect(self.back_requested.emit)
        entete.addWidget(btn_retour)
        titre = QLabel("Avancement d'Ecolage")
        titre.setStyleSheet("font-size: 18px; font-weight: bold;")
        entete.addWidget(titre)
        entete.addStretch()
        layout.addLayout(entete)

        formulaire = QFrame()
        formulaire.setStyleSheet(
            "QFrame { background: white; border-radius: 8px; }"
        )
        form = QFormLayout(formulaire)
        form.setContentsMargins(15, 15, 15, 15)
        form.setSpacing(10)

        self.input_matricule = QLineEdit()
        self.input_matricule.setPlaceholderText("Saisir le matricule")
        form.addRow("Matricule :", self.input_matricule)

        self.input_nom = QLineEdit()
        self.input_nom.setReadOnly(True)
        form.addRow("Nom :", self.input_nom)

        self.input_prenom = QLineEdit()
        self.input_prenom.setReadOnly(True)
        form.addRow("Prenom :", self.input_prenom)

        self.input_classe = QLineEdit()
        self.input_classe.setReadOnly(True)
        form.addRow("Classe :", self.input_classe)

        self.input_annee = QLineEdit()
        self.input_annee.setReadOnly(True)
        form.addRow("Annee Scolaire :", self.input_annee)

        mois_widget = QWidget()
        mois_layout = QHBoxLayout(mois_widget)
        mois_layout.setContentsMargins(0, 0, 0, 0)
        self.checks_mois = {}
        for m in MOIS:
            cb = QCheckBox(m)
            self.checks_mois[m] = cb
            cb.stateChanged.connect(
                lambda state, c=cb: self._couleur_mois_manuel(c)
            )
            mois_layout.addWidget(cb)
        mois_layout.addStretch()
        form.addRow("Mois :", mois_widget)

        self.input_montant = QDoubleSpinBox()
        self.input_montant.setRange(0, 10000000)
        self.input_montant.setDecimals(2)
        self.input_montant.setSuffix(" KMF")
        form.addRow("Montant Avance :", self.input_montant)

        self.input_date = QDateEdit()
        self.input_date.setCalendarPopup(True)
        self.input_date.setDate(QDate.currentDate())
        self.input_date.setReadOnly(True)
        form.addRow("Date du jour :", self.input_date)

        layout.addWidget(formulaire)

        boutons = QHBoxLayout()
        self.btn_enregistrer = QPushButton("Enregistrer")
        self.btn_enregistrer.clicked.connect(self._enregistrer)
        boutons.addWidget(self.btn_enregistrer)
        self.btn_modifier = QPushButton("Modifier")
        self.btn_modifier.clicked.connect(self._modifier)
        boutons.addWidget(self.btn_modifier)
        self.btn_supprimer = QPushButton("Supprimer")
        self.btn_supprimer.clicked.connect(self._supprimer)
        boutons.addWidget(self.btn_supprimer)
        self.btn_imprimer = QPushButton("Imprimer")
        self.btn_imprimer.clicked.connect(self._imprimer)
        boutons.addWidget(self.btn_imprimer)
        boutons.addStretch()
        layout.addLayout(boutons)

        filtres = QHBoxLayout()
        filtres.addWidget(QLabel("Filtrer par Mois :"))
        self.filtre_mois = QComboBox()
        self.filtre_mois.addItem("Tous")
        for m in MOIS:
            self.filtre_mois.addItem(m)
        self.filtre_mois.currentTextChanged.connect(
            self._appliquer_filtres
        )
        filtres.addWidget(self.filtre_mois)

        filtres.addWidget(QLabel("Filtrer par Date :"))
        self.filtre_date = QDateEdit()
        self.filtre_date.setCalendarPopup(True)
        self.filtre_date.setDate(QDate.currentDate())
        self.filtre_date.dateChanged.connect(
            self._appliquer_filtres
        )
        filtres.addWidget(self.filtre_date)
        filtres.addStretch()
        layout.addLayout(filtres)

        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "Matricule", "Nom", "Prenom", "Classe",
            "Annee Scolaire", "Mois", "Montant Avance", "Date",
        ])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(self.table)

        self.lbl_total = QLabel("Total Montant Avance : 0 KMF")
        self.lbl_total.setStyleSheet(
            "font-size: 14px; font-weight: bold; color: #102a43;"
        )
        layout.addWidget(self.lbl_total)

        self.input_matricule.editingFinished.connect(
            self._rechercher_eleve
        )
        self.input_matricule.returnPressed.connect(
            self._rechercher_eleve
        )

    def _rechercher_eleve(self):
        matricule = self.input_matricule.text().strip()
        if not matricule:
            return
        try:
            data = self.api_client.request(
                "GET",
                "/api/students",
                params={"search": matricule, "limit": 10},
                authenticated=True,
            )
            eleves = (
                data if isinstance(data, list)
                else data.get("results", data.get("items", []))
            )
            eleve = None
            for e in eleves:
                if str(e.get("matricule", "")).strip() == matricule:
                    eleve = e
                    break
            if eleve is None and eleves:
                eleve = eleves[0]
            if eleve:
                self._eleve_courant = eleve
                self.input_nom.setText(
                    str(eleve.get("nom") or eleve.get("last_name") or "")
                )
                self.input_prenom.setText(
                    str(eleve.get("prenom") or eleve.get("first_name") or "")
                )
                classe = (
                    eleve.get("classe") or eleve.get("classe_nom") or ""
                )
                if isinstance(classe, dict):
                    classe = classe.get("nom", "")
                self.input_classe.setText(str(classe))
                annee = (
                    eleve.get("annee_scolaire")
                    or eleve.get("school_year") or ""
                )
                if isinstance(annee, dict):
                    annee = annee.get("libelle", annee.get("nom", ""))
                self.input_annee.setText(str(annee))
                self._verifier_mois_payes(eleve.get("id"))
                self._charger_ecolage_max(eleve)
            else:
                self._eleve_courant = None
                self.input_nom.clear()
                self.input_prenom.clear()
                self.input_classe.clear()
                self.input_annee.clear()
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur", f"Recherche eleve impossible : {e}"
            )

    def _couleur_mois_manuel(self, cb):
        """Colore en vert les mois coches manuellement."""
        if cb.isEnabled() and cb.isChecked():
            cb.setStyleSheet(
                "QCheckBox { color: green; }"
            )
        elif cb.isEnabled() and not cb.isChecked():
            cb.setStyleSheet("")

    def _charger_ecolage_max(self, eleve):
        """Limite le montant a l'ecolage mensuel de l'eleve."""
        try:
            classe_id = eleve.get("classe_id")
            if classe_id is None and isinstance(
                eleve.get("classe"), dict
            ):
                classe_id = eleve["classe"].get("id")
            mode = str(
                eleve.get("mode_paiement") or "Normal"
            )
            data = self.api_client.request(
                "GET",
                "/api/ecolage/rules",
                authenticated=True,
            )
            regles = (
                data if isinstance(data, list)
                else data.get("results", data.get("items", []))
            )
            montant_max = None
            for r in regles:
                if (
                    r.get("classe_id") == classe_id
                    and str(r.get("mode_paiement") or "") == mode
                ):
                    montant_max = r.get("montant")
                    break
            if montant_max:
                self.input_montant.setMaximum(float(montant_max))
            else:
                self.input_montant.setMaximum(10000000)
        except Exception as e:
            print(f"[AVANCEMENT] Ecolage max non charge : {e}")

    def _verifier_mois_payes(self, student_id):
        """Avancement = vert ; Scolarite paye = rouge/grise."""
        if not student_id:
            return
        try:
            data = self.api_client.request(
                "GET",
                "/api/student-payments",
                params={"student_id": student_id},
                authenticated=True,
            )
            paiements = (
                data if isinstance(data, list)
                else data.get("results", data.get("items", []))
            )
            mois_payes_scolarite = set()
            mois_avances = set()
            for p in paiements:
                mode = str(p.get("mode_paiement") or "")
                mois = p.get("mois")
                if not mois:
                    continue
                mois_norm = self._normaliser_mois(mois)
                if mode in ("Normal", "Boursier"):
                    mois_payes_scolarite.add(mois_norm)
                elif mode == "Avancement":
                    mois_avances.add(mois_norm)
            for m, cb in self.checks_mois.items():
                m_norm = self._normaliser_mois(m)
                if m_norm in mois_payes_scolarite:
                    cb.setChecked(True)
                    cb.setDisabled(True)
                    cb.setStyleSheet(
                        "QCheckBox { color: red; }"
                    )
                elif m_norm in mois_avances:
                    cb.setChecked(True)
                    cb.setDisabled(False)
                    cb.setStyleSheet(
                        "QCheckBox { color: green; }"
                    )
                else:
                    cb.setDisabled(False)
                    cb.setStyleSheet("")
            # Recharger la table (tous les avancements)
            self._recharger_table()
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur",
                f"Verification des mois payes impossible : {e}"
            )


    def _normaliser_mois(self, texte):
        """Normalise un nom de mois (sans accent, minuscule)."""
        import unicodedata
        texte = str(texte or "").strip().lower()
        texte = unicodedata.normalize("NFKD", texte)
        texte = "".join(
            c for c in texte if not unicodedata.combining(c)
        )
        return texte

    def _enregistrer(self):
        if self._eleve_courant is None:
            QMessageBox.warning(
                self, "Attention",
                "Veuillez saisir un matricule valide."
            )
            return
        mois_selectionnes = [
            m for m, cb in self.checks_mois.items()
            if cb.isChecked() and cb.isEnabled()
        ]
        if not mois_selectionnes:
            QMessageBox.warning(
                self, "Attention",
                "Veuillez cocher au moins un mois non paye."
            )
            return
        montant = self.input_montant.value()
        if montant <= 0:
            QMessageBox.warning(
                self, "Attention",
                "Veuillez saisir un montant superieur a 0."
            )
            return

        # Verifier que le mois precedent est paye
        for m in mois_selectionnes:
            idx_m = MOIS.index(m)
            if idx_m == 0:
                continue
            mois_precedent = MOIS[idx_m - 1]
            cb_prec = self.checks_mois.get(mois_precedent)
            if cb_prec is not None and cb_prec.isEnabled():
                QMessageBox.warning(
                    self, "Attention",
                    f"Le mois {mois_precedent} n'est pas paye. "
                    f"Veuillez le regler avant d'avancer sur {m}."
                )
                return

        eleve = self._eleve_courant
        eleve_id = eleve.get("id")
        school_year_id = eleve.get("school_year_id")
        classe_id = eleve.get("classe_id")
        if classe_id is None and isinstance(
            eleve.get("classe"), dict
        ):
            classe_id = eleve["classe"].get("id")
        if school_year_id is None or classe_id is None:
            QMessageBox.warning(
                self, "Attention",
                "Annee scolaire ou classe manquante."
            )
            return
        date_str = self.input_date.date().toString("yyyy-MM-dd")
        # Verifier l'unicite : 1 matricule = 1 avancement par jour
        try:
            data = self.api_client.request(
                "GET",
                "/api/student-payments",
                params={"student_id": eleve_id},
                authenticated=True,
            )
            paiements = (
                data if isinstance(data, list)
                else data.get("results", data.get("items", []))
            )
            for p in paiements:
                if (
                    str(p.get("mode_paiement") or "") == "Avancement"
                    and str(p.get("date_paiement") or "")[:10] == date_str
                ):
                    QMessageBox.warning(
                        self, "Attention",
                        "Un avancement a deja ete enregistre "
                        "pour cet eleve a cette date."
                    )
                    return
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur",
                f"Verification unicite impossible : {e}"
            )
            return
        payload = {
            "student_id": eleve_id,
            "school_year_id": school_year_id,
            "classe_id": classe_id,
            "mois": mois_selectionnes,
            "montant": montant,
            "mode_paiement": "Avancement",
            "dates_paiement": {
                m: date_str for m in mois_selectionnes
            },
        }
        try:
            self.api_client.request(
                "POST",
                "/api/student-payments",
                json=payload,
                authenticated=True,
            )
            QMessageBox.information(
                self, "Succes", "Avancement enregistre."
            )
            self._recharger_table()
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur", f"Enregistrement impossible : {e}"
            )

    def _recharger_table(self):
        """Affiche TOUS les avancements enregistres (tous eleves)."""
        try:
            data = self.api_client.request(
                "GET",
                "/api/student-payments",
                authenticated=True,
            )
            paiements = (
                data if isinstance(data, list)
                else data.get("results", data.get("items", []))
            )
            avancements = [
                p for p in paiements
                if str(p.get("mode_paiement") or "") == "Avancement"
            ]
            # Collecter les paiements payes (Normal/Boursier)
            paiements_payes = set()
            for p2 in paiements:
                mode2 = str(p2.get("mode_paiement") or "")
                if mode2 in ("Normal", "Boursier"):
                    sid2 = p2.get("student_id")
                    m2 = self._normaliser_mois(
                        p2.get("mois") or ""
                    )
                    if sid2 and m2:
                        paiements_payes.add((sid2, m2))
            # Recuperer tous les eleves pour remplir Nom/Prenom/Classe
            eleves_data = self.api_client.request(
                "GET",
                "/api/students",
                params={"limit": 500},
                authenticated=True,
            )
            eleves = (
                eleves_data if isinstance(eleves_data, list)
                else eleves_data.get("results", [])
            )
            eleves_dict = {e.get("id"): e for e in eleves}
            self._avancements = avancements
            self.table.setRowCount(len(avancements))
            total = 0.0
            for i, p in enumerate(avancements):
                eleve = eleves_dict.get(p.get("student_id"), {})
                matricule = str(eleve.get("matricule", ""))
                nom = str(
                    eleve.get("nom")
                    or eleve.get("last_name") or ""
                )
                prenom = str(
                    eleve.get("prenom")
                    or eleve.get("first_name") or ""
                )
                classe = (
                    eleve.get("classe")
                    or eleve.get("classe_nom") or ""
                )
                if isinstance(classe, dict):
                    classe = classe.get("nom", "")
                classe = str(classe)
                annee = (
                    eleve.get("annee_scolaire")
                    or eleve.get("school_year") or ""
                )
                if isinstance(annee, dict):
                    annee = annee.get(
                        "libelle", annee.get("nom", "")
                    )
                annee = str(annee)
                montant = float(p.get("montant", 0) or 0)
                total += montant
                date_str = str(
                    p.get("date_paiement") or ""
                )[:10]
                if date_str:
                    parts = date_str.split("-")
                    if len(parts) == 3:
                        date_str = (
                            f"{parts[2]}-{parts[1]}-{parts[0]}"
                        )
                valeurs = [
                    matricule, nom, prenom, classe, annee,
                    str(p.get("mois", "")),
                    f"{montant:.2f}",
                    date_str,
                ]
                for j, v in enumerate(valeurs):
                    self.table.setItem(
                        i, j, QTableWidgetItem(v)
                    )
                # Colorer la ligne en vert si le mois est paye
                if (
                    p.get("student_id"),
                    self._normaliser_mois(
                        p.get("mois") or ""
                    )
                ) in paiements_payes:
                    for col in range(self.table.columnCount()):
                        item = self.table.item(i, col)
                        if item:
                            item.setBackground(
                                QColor(144, 238, 144)
                            )
            self.lbl_total.setText(
                f"Total Montant Avance : {total:.2f} KMF"
            )
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur",
                f"Chargement impossible : {e}"
            )


    def _appliquer_filtres(self):
        self._recharger_table()

    def _modifier(self):
        QMessageBox.information(
            self, "Modifier",
            "Selectionnez une ligne puis modifiez les champs."
        )

    def _supprimer(self):
        ligne = self.table.currentRow()
        if ligne < 0 or ligne >= len(
            getattr(self, "_avancements", [])
        ):
            QMessageBox.warning(
                self, "Attention",
                "Veuillez selectionner une ligne a supprimer."
            )
            return
        avancement = self._avancements[ligne]
        student_id = avancement.get("student_id")
        school_year_id = avancement.get("school_year_id")
        mois = avancement.get("mois")
        if not student_id or not school_year_id or not mois:
            QMessageBox.warning(
                self, "Erreur",
                "Informations insuffisantes pour supprimer."
            )
            return
        reponse = QMessageBox.question(
            self, "Confirmer",
            f"Supprimer l'avancement du mois {mois} ?",
        )
        if reponse != QMessageBox.Yes:
            return
        try:
            self.api_client.request(
                "DELETE",
                "/api/student-payments",
                params={
                    "student_id": student_id,
                    "school_year_id": school_year_id,
                    "mois": mois,
                },
                authenticated=True,
            )
            QMessageBox.information(
                self, "Succes", "Avancement supprime."
            )
            self._recharger_table()
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur",
                f"Suppression impossible : {e}"
            )


    def _imprimer(self):
        QMessageBox.information(
            self, "Imprimer",
            "Impression a implementer."
        )




