# -*- coding: utf-8 -*-
from __future__ import annotations

from decimal import Decimal, ROUND_HALF_UP
from itertools import groupby

from PySide6.QtCore import Qt, QDate, Signal
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QAbstractItemView, QComboBox, QFormLayout, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

TYPES = ["Devoir", "Interrogation", "Composition"]
BIMESTRES = ["Bimestre %d" % i for i in range(1, 6)]
COLONNES = ["Matière", "Type", "Bimestre", "Année scolaire", "Note /10", "Date"]


def _liste(data):
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for cle in ("results", "items", "data"):
            v = data.get(cle)
            if isinstance(v, list):
                return v
    return []


def _nom_matiere(o):
    if isinstance(o, str):
        return o.strip()
    if not isinstance(o, dict):
        return ""
    for cle in ("subject_nom", "matiere", "nom", "name", "libelle", "subject_name"):
        v = o.get(cle)
        if isinstance(v, str) and v.strip():
            return v.strip()
    sub = o.get("subject")
    if isinstance(sub, dict):
        return _nom_matiere(sub)
    return ""


def _fmt(valeur):
    d = Decimal(str(valeur)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    t = format(d, "f")
    if "." in t:
        t = t.rstrip("0").rstrip(".")
    return t


def _moyenne(notes):
    total = sum((Decimal(str(n)) for n in notes), Decimal("0"))
    return total / len(notes)


def _date_fr(iso):
    p = str(iso or "")[:10].split("-")
    return "%s/%s/%s" % (p[2], p[1], p[0]) if len(p) == 3 else str(iso or "")


class DevoirsScolairesView(QWidget):
    """Notes des devoirs, interrogations et compositions d'un élève."""

    back_requested = Signal()

    def __init__(self, api_client, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self._eleve = None
        self._classe_id = None
        self._lignes = []
        self._annees = []
        self._ctrl_id = None
        self._dernier_matricule = ""
        self._construire_ui()
        self._charger_annees()

    # ------------------------------------------------------------ UI
    def _construire_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)

        entete = QHBoxLayout()
        btn_retour = QPushButton("< Retour")
        btn_retour.clicked.connect(self.back_requested.emit)
        entete.addWidget(btn_retour)
        titre = QLabel("Devoirs Scolaires")
        titre.setStyleSheet("font-size: 18px; font-weight: bold;")
        entete.addWidget(titre)
        entete.addStretch()
        layout.addLayout(entete)

        formulaire = QFrame()
        formulaire.setStyleSheet("QFrame { background: white; border-radius: 8px; }")
        form = QFormLayout(formulaire)
        form.setContentsMargins(15, 15, 15, 15)
        form.setSpacing(10)

        self.input_matricule = QLineEdit()
        self.input_matricule.setPlaceholderText("Saisir le matricule")
        form.addRow("Matricule :", self.input_matricule)

        self.combo_annee = QComboBox()
        form.addRow("Année scolaire :", self.combo_annee)

        self.combo_bimestre = QComboBox()
        self.combo_bimestre.addItems(BIMESTRES)
        form.addRow("Bimestre :", self.combo_bimestre)

        self.input_nom = QLineEdit()
        self.input_nom.setReadOnly(True)
        form.addRow("Nom et Prénom :", self.input_nom)

        self.input_classe = QLineEdit()
        self.input_classe.setReadOnly(True)
        form.addRow("Classe :", self.input_classe)

        self.combo_type = QComboBox()
        self.combo_type.addItems(TYPES)
        form.addRow("Type du contrôle :", self.combo_type)

        self.combo_matiere = QComboBox()
        form.addRow("Matière :", self.combo_matiere)

        self.input_note = QLineEdit()
        self.input_note.setPlaceholderText("Note sur 10 (0 à 10)")
        form.addRow("Note /10 :", self.input_note)

        self.input_date = QLineEdit()
        self.input_date.setReadOnly(True)
        self.input_date.setText(QDate.currentDate().toString("dd/MM/yyyy"))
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
        self.btn_nouveau = QPushButton("Nouveau")
        self.btn_nouveau.clicked.connect(self._nouveau)
        boutons.addWidget(self.btn_nouveau)
        boutons.addStretch()
        layout.addLayout(boutons)

        self.lbl_info = QLabel("")
        self.lbl_info.setStyleSheet("color: #0b6b2e; font-weight: bold;")
        layout.addWidget(self.lbl_info)

        self.table = QTableWidget()
        self.table.setColumnCount(len(COLONNES))
        self.table.setHorizontalHeaderLabels(COLONNES)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.table)

        self.input_matricule.textEdited.connect(self._matricule_modifie)
        self.input_matricule.editingFinished.connect(self._rechercher_eleve)
        self.input_matricule.returnPressed.connect(self._rechercher_eleve)
        self.input_note.returnPressed.connect(self._enregistrer)
        self.table.itemSelectionChanged.connect(self._on_selection)

    def showEvent(self, event):
        self.input_date.setText(QDate.currentDate().toString("dd/MM/yyyy"))
        super().showEvent(event)

    # ------------------------------------------------------------ API
    def _req(self, methode, chemin, **kw):
        return self.api_client.request(methode, chemin, authenticated=True, **kw)

    def _alerte(self, titre, texte):
        QMessageBox.warning(self, titre, texte)

    def _charger_annees(self):
        try:
            data = self._req("GET", "/api/school-years/all")
        except Exception as e:
            self._alerte("Erreur", "Impossible de charger les années scolaires : %s" % e)
            return
        self._annees = [a for a in _liste(data) if isinstance(a, dict)]
        self.combo_annee.clear()
        for a in self._annees:
            libelle = str(a.get("libelle") or a.get("nom") or a.get("name") or a.get("id"))
            self.combo_annee.addItem(libelle, a.get("id"))
        for i, a in enumerate(self._annees):
            if a.get("is_active"):
                self.combo_annee.setCurrentIndex(i)
                break

    def _annee_libelle(self, annee_id):
        for i in range(self.combo_annee.count()):
            if self.combo_annee.itemData(i) == annee_id:
                return self.combo_annee.itemText(i)
        return "" if annee_id is None else str(annee_id)

    # ------------------------------------------------------------ élève
    def _matricule_modifie(self, _texte=""):
        self._dernier_matricule = ""

    def _vider_eleve(self):
        self._eleve = None
        self._classe_id = None
        self._lignes = []
        self._ctrl_id = None
        self.input_nom.clear()
        self.input_classe.clear()
        self.combo_matiere.clear()
        self._remplir_table()

    def _rechercher_eleve(self):
        matricule = self.input_matricule.text().strip()
        if not matricule:
            self._vider_eleve()
            return
        if matricule == self._dernier_matricule:
            return
        self._dernier_matricule = matricule
        try:
            data = self._req("GET", "/api/students", params={"search": matricule, "limit": 10})
            eleve = next(
                (e for e in _liste(data)
                 if str(e.get("matricule", "")).strip() == matricule),
                None,
            )
        except Exception as e:
            self._alerte("Erreur", "Recherche de l'élève impossible : %s" % e)
            return
        if eleve is None:
            self._vider_eleve()
            self._alerte("Matricule introuvable", "Aucun élève avec le matricule %s." % matricule)
            return

        self._eleve = eleve
        nom = str(eleve.get("nom") or eleve.get("last_name") or "")
        prenom = str(eleve.get("prenom") or eleve.get("first_name") or "")
        self.input_nom.setText((nom + " " + prenom).strip())

        classe = eleve.get("classe") or eleve.get("classe_nom") or ""
        classe_id = eleve.get("classe_id")
        if isinstance(classe, dict):
            classe_id = classe_id or classe.get("id")
            classe = classe.get("nom", "")
        self._classe_id = classe_id
        self.input_classe.setText(str(classe))

        self._selectionner_annee(eleve)
        self._charger_matieres()
        self._ctrl_id = None
        self._recharger_lignes()

    def _selectionner_annee(self, eleve):
        cible = eleve.get("school_year_id")
        annee = eleve.get("annee_scolaire") or eleve.get("school_year")
        libelle = ""
        if isinstance(annee, dict):
            cible = cible or annee.get("id")
            libelle = str(annee.get("libelle", annee.get("nom", "")))
        elif annee:
            libelle = str(annee)
        for i in range(self.combo_annee.count()):
            if cible is not None and self.combo_annee.itemData(i) == cible:
                self.combo_annee.setCurrentIndex(i)
                return
        for i in range(self.combo_annee.count()):
            if libelle and self.combo_annee.itemText(i).strip() == libelle.strip():
                self.combo_annee.setCurrentIndex(i)
                return

    def _charger_matieres(self):
        self.combo_matiere.clear()
        if not self._classe_id:
            return
        try:
            data = self._req("GET", "/api/classes/%d/subjects" % int(self._classe_id))
        except Exception as e:
            self._alerte("Erreur", "Impossible de charger les matières : %s" % e)
            return
        noms = []
        for o in _liste(data):
            n = _nom_matiere(o)
            if n and n not in noms:
                noms.append(n)
        self.combo_matiere.addItems(noms)

    # ------------------------------------------------------------ table
    def _recharger_lignes(self):
        if not self._eleve:
            self._lignes = []
        else:
            try:
                data = self._req("GET", "/api/devoirs", params={"student_id": int(self._eleve.get("id"))})
                self._lignes = [l for l in _liste(data) if isinstance(l, dict)]
            except Exception as e:
                self._lignes = []
                self._alerte("Erreur", "Impossible de charger les notes : %s" % e)
        self._remplir_table()

    def _remplir_table(self):
        t = self.table
        t.blockSignals(True)
        t.clearSpans()
        t.setRowCount(0)

        def cle_groupe(l):
            return (
                str(l.get("matiere") or "").casefold(),
                self._annee_libelle(l.get("school_year_id")),
                str(l.get("bimestre") or ""),
            )

        def cle_tri(l):
            ty = l.get("type_controle")
            return cle_groupe(l) + (TYPES.index(ty) if ty in TYPES else 9, l.get("id") or 0)

        for _, groupe in groupby(sorted(self._lignes, key=cle_tri), key=cle_groupe):
            groupe = list(groupe)
            for l in groupe:
                self._ajouter_ligne(l)
            self._ajouter_total([float(l.get("note") or 0) for l in groupe])
        t.blockSignals(False)

    def _ajouter_ligne(self, l):
        t = self.table
        row = t.rowCount()
        t.insertRow(row)
        valeurs = [
            str(l.get("matiere") or ""),
            str(l.get("type_controle") or ""),
            str(l.get("bimestre") or ""),
            self._annee_libelle(l.get("school_year_id")),
            _fmt(l.get("note") or 0),
            _date_fr(l.get("date_controle")),
        ]
        for col, v in enumerate(valeurs):
            it = QTableWidgetItem(v)
            if col == 4:
                it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            if col == 0:
                it.setData(Qt.UserRole, l.get("id"))
            t.setItem(row, col, it)

    def _ajouter_total(self, notes):
        t = self.table
        row = t.rowCount()
        t.insertRow(row)
        it = QTableWidgetItem("Total + Moyenne = %s" % _fmt(_moyenne(notes)))
        police = QFont()
        police.setBold(True)
        it.setFont(police)
        it.setBackground(QColor("#e8f1ff"))
        it.setFlags(Qt.ItemIsEnabled)
        t.setItem(row, 0, it)
        t.setSpan(row, 0, 1, len(COLONNES))

    def _on_selection(self):
        row = self.table.currentRow()
        if row < 0:
            return
        it = self.table.item(row, 0)
        ident = it.data(Qt.UserRole) if it else None
        if ident is None:
            return
        ligne = next((l for l in self._lignes if l.get("id") == ident), None)
        if not ligne:
            return
        self._ctrl_id = ident
        for w in (self.combo_bimestre, self.combo_type, self.combo_matiere, self.combo_annee):
            w.blockSignals(True)
        i = self.combo_bimestre.findText(str(ligne.get("bimestre") or ""))
        if i >= 0:
            self.combo_bimestre.setCurrentIndex(i)
        i = self.combo_type.findText(str(ligne.get("type_controle") or ""))
        if i >= 0:
            self.combo_type.setCurrentIndex(i)
        matiere = str(ligne.get("matiere") or "")
        i = self.combo_matiere.findText(matiere)
        if i < 0 and matiere:
            self.combo_matiere.addItem(matiere)
            i = self.combo_matiere.findText(matiere)
        self.combo_matiere.setCurrentIndex(i)
        for k in range(self.combo_annee.count()):
            if self.combo_annee.itemData(k) == ligne.get("school_year_id"):
                self.combo_annee.setCurrentIndex(k)
                break
        for w in (self.combo_bimestre, self.combo_type, self.combo_matiere, self.combo_annee):
            w.blockSignals(False)
        self.input_note.setText(_fmt(ligne.get("note") or 0))

    # ------------------------------------------------------------ actions
    def _lire_saisie(self):
        if not self._eleve:
            self._alerte("Élève", "Saisissez d'abord un matricule valide.")
            return None
        if self.combo_annee.currentIndex() < 0:
            self._alerte("Année scolaire", "Sélectionnez l'année scolaire.")
            return None
        matiere = self.combo_matiere.currentText().strip()
        if not matiere:
            self._alerte("Matière", "Sélectionnez la matière.")
            return None
        texte = self.input_note.text().strip().replace(",", ".")
        if not texte:
            self._alerte("Note", "Saisissez la note.")
            return None
        try:
            note = float(texte)
        except ValueError:
            self._alerte("Note", "La note saisie n'est pas valide.")
            return None
        if note < 0:
            self._alerte("Note", "La note ne peut pas être négative.")
            return None
        if note > 10:
            self._alerte("Note", "La note ne peut pas être supérieure à 10.")
            return None
        return {
            "student_id": int(self._eleve.get("id")),
            "matricule": str(self._eleve.get("matricule") or ""),
            "school_year_id": self.combo_annee.currentData(),
            "bimestre": self.combo_bimestre.currentText(),
            "type_controle": self.combo_type.currentText(),
            "matiere": matiere,
            "note": note,
        }

    def _doublon(self, p, ignorer_id=None):
        for l in self._lignes:
            if (
                l.get("id") != ignorer_id
                and l.get("school_year_id") == p["school_year_id"]
                and str(l.get("bimestre")) == p["bimestre"]
                and str(l.get("type_controle")) == p["type_controle"]
                and str(l.get("matiere") or "").casefold() == p["matiere"].casefold()
            ):
                return True
        return False

    def _enregistrer(self):
        p = self._lire_saisie()
        if p is None:
            return
        if self._doublon(p):
            rep = QMessageBox.question(
                self, "Note existante",
                "Une note de ce type existe déjà pour cette matière et ce bimestre.\nAjouter quand même ?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if rep != QMessageBox.Yes:
                return
        try:
            self._req("POST", "/api/devoirs", json=p)
        except Exception as e:
            self._alerte("Erreur", "Enregistrement impossible : %s" % e)
            return
        self._apres_action("Note enregistrée.")

    def _modifier(self):
        if self._ctrl_id is None:
            self._alerte("Modifier", "Sélectionnez d'abord une ligne dans la table.")
            return
        p = self._lire_saisie()
        if p is None:
            return
        try:
            self._req("PUT", "/api/devoirs/%d" % int(self._ctrl_id), json=p)
        except Exception as e:
            self._alerte("Erreur", "Modification impossible : %s" % e)
            return
        self._apres_action("Note modifiée.")

    def _supprimer(self):
        if self._ctrl_id is None:
            self._alerte("Supprimer", "Sélectionnez d'abord une ligne dans la table.")
            return
        rep = QMessageBox.question(
            self, "Supprimer", "Supprimer cette note ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if rep != QMessageBox.Yes:
            return
        try:
            self._req("DELETE", "/api/devoirs/%d" % int(self._ctrl_id))
        except Exception as e:
            self._alerte("Erreur", "Suppression impossible : %s" % e)
            return
        self._apres_action("Note supprimée.")

    def _nouveau(self):
        self._ctrl_id = None
        self.table.clearSelection()
        self.input_note.clear()
        self.lbl_info.setText("")

    def _apres_action(self, message):
        self._ctrl_id = None
        self.input_note.clear()
        self._recharger_lignes()
        self.table.clearSelection()
        self.lbl_info.setText(message)
