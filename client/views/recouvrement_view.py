# -*- coding: utf-8 -*-
from datetime import datetime
from PySide6.QtCore import Qt, QDate, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QHeaderView, QDialog,
    QFormLayout, QComboBox, QDateEdit, QLineEdit, QMessageBox,
    QSpinBox,
)

MOIS = [
    "Septembre", "Octobre", "Novembre", "Décembre",
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
]


def _norm(m):
    return (str(m or "").strip().lower()
            .replace("é", "e").replace("è", "e"))


def _mois_en_cours():
    m = QDate.currentDate().month()
    return {
        1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril",
        5: "Mai", 6: "Juin", 9: "Septembre",
        10: "Octobre", 11: "Novembre", 12: "Décembre",
    }.get(m, "Juin")


def _classe_nom(e):
    c = e.get("classe")
    if isinstance(c, dict):
        return c.get("nom") or c.get("libelle") or ""
    return e.get("classe_nom") or ""


def _annee_nom(e):
    a = e.get("school_year")
    if isinstance(a, dict):
        return (a.get("annee") or a.get("libelle")
                or a.get("nom") or "")
    return e.get("school_year_nom") or ""


class RecouvrementView(QWidget):
    back_requested = Signal()

    def __init__(self, api_client, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.setWindowTitle("Recouvrement")
        self.eleves_lignes = []
        self.lignes_affichees = []

        layout = QVBoxLayout(self)

        barre_haut = QHBoxLayout()
        btn_retour = QPushButton("← Retour")
        btn_retour.clicked.connect(self.back_requested.emit)
        barre_haut.addWidget(btn_retour)
        barre_haut.addStretch()
        layout.addLayout(barre_haut)

        titre = QLabel("RECOUVREMENT — Élèves non réglés")
        titre.setStyleSheet("font-size: 16pt; font-weight: bold;")
        layout.addWidget(titre)

        self.label_total = QLabel("Total de Recouvrement : 0 KMF")
        self.label_total.setStyleSheet(
            "color: #b91c1c; font-weight: bold; font-size: 12pt;"
        )
        layout.addWidget(self.label_total)

        self.label_compteur = QLabel(
            "Élèves non payés : 0 | Filtrés : 0"
        )
        self.label_compteur.setStyleSheet("font-weight: bold;")
        layout.addWidget(self.label_compteur)

        filtres = QHBoxLayout()
        filtres.addWidget(QLabel("Matricule :"))
        self.filtre_matricule = QLineEdit()
        self.filtre_matricule.setPlaceholderText(
            "Filtrer par matricule"
        )
        self.filtre_matricule.textChanged.connect(
            self.appliquer_filtres
        )
        filtres.addWidget(self.filtre_matricule)
        filtres.addWidget(QLabel("Mois non payé :"))
        self.filtre_mois = QComboBox()
        self.filtre_mois.addItem("Tous les mois")
        self.filtre_mois.addItems(MOIS)
        self.filtre_mois.currentTextChanged.connect(
            self.appliquer_filtres
        )
        filtres.addWidget(self.filtre_mois)
        filtres.addWidget(QLabel("Année scolaire :"))
        self.filtre_annee = QComboBox()
        self.filtre_annee.addItem("Toutes les années", None)
        self.filtre_annee.currentTextChanged.connect(
            self.appliquer_filtres
        )
        filtres.addWidget(self.filtre_annee)
        btn_actualiser = QPushButton("Actualiser")
        btn_actualiser.clicked.connect(self.charger)
        filtres.addWidget(btn_actualiser)
        self.btn_modifier = QPushButton("Modifier")
        self.btn_modifier.clicked.connect(self._modifier)
        filtres.addWidget(self.btn_modifier)
        filtres.addStretch()
        layout.addLayout(filtres)

        self.table = QTableWidget()
        self.table.setColumnCount(11)
        self.table.setHorizontalHeaderLabels([
            "Matricule", "Nom et prénom", "Classe",
            "Année scolaire",
            "Tél. parent", "Écolage mensuel", "Montant total",
            "Date payée", "Mois non payés", "Rendez-vous",
            "Observation",
        ])
        self.table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table.setSelectionBehavior(
            QTableWidget.SelectRows
        )
        self.table.setSelectionMode(
            QTableWidget.SingleSelection
        )
        layout.addWidget(self.table)

    def _charger_tous_les_eleves(self):
        tous = []
        page = 1
        while True:
            data = self.api_client.request(
                "GET", "/api/students",
                params={"page": page, "limit": 500},
            ) or []
            if isinstance(data, dict):
                data = (data.get("results")
                        or data.get("items") or [])
            if not data:
                break
            tous.extend(data)
            if len(data) < 500:
                break
            page += 1
        return tous

    def charger(self):
        try:
            eleves = self._charger_tous_les_eleves()
            regles = self.api_client.request(
                "GET", "/api/ecolage/rules"
            ) or []
            if isinstance(regles, dict):
                regles = (regles.get("results")
                          or regles.get("items") or [])
            paiements = self.api_client.request(
                "GET", "/api/student-payments"
            ) or []
            if isinstance(paiements, dict):
                paiements = (paiements.get("results")
                             or paiements.get("items") or [])
            rappels = self.api_client.request(
                "GET", "/api/recouvrement/recalls"
            ) or []
            if isinstance(rappels, dict):
                rappels = (rappels.get("results")
                           or rappels.get("items") or [])
            annees = self.api_client.request(
                "GET", "/api/school-years/all"
            ) or []
            if isinstance(annees, dict):
                annees = (annees.get("results")
                          or annees.get("items") or [])
            self._remplir_annees(annees)
        except Exception as e:
            QMessageBox.warning(
                self, "Recouvrement",
                "Chargement impossible.\n\n" + str(e)
            )
            return

        ecolage_par_classe = {}
        for r in regles:
            if not isinstance(r, dict):
                continue
            cid = r.get("classe_id")
            if cid is None:
                continue
            actuel = ecolage_par_classe.get(cid)
            if actuel is None or (
                r.get("mode_paiement") == "Normal"
            ):
                ecolage_par_classe[cid] = float(
                    r.get("montant") or 0
                )

        par_eleve = {}
        for p in paiements:
            if isinstance(p, dict):
                par_eleve.setdefault(
                    p.get("student_id"), []
                ).append(p)

        par_rappel = {}
        for r in rappels:
            if isinstance(r, dict):
                cle = (r.get("student_id"),
                       r.get("school_year_id"))
                actuel = par_rappel.get(cle)
                if (actuel is None
                        or (r.get("id") or 0)
                        > (actuel.get("id") or 0)):
                    par_rappel[cle] = r

        lignes = []
        for e in eleves:
            if not isinstance(e, dict):
                continue
            sid = e.get("id")
            pays = par_eleve.get(sid, [])
            payes = {
                _norm(p.get("mois"))
                for p in pays if p.get("mois")
            }
            mois_encours = _mois_en_cours()
            ordre = [
                "Septembre", "Octobre", "Novembre", "Décembre",
                "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            ]
            idx = (
                ordre.index(mois_encours)
                if mois_encours in ordre
                else len(ordre)
            )
            ordre = [
                "Septembre", "Octobre", "Novembre", "Décembre",
                "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            ]
            mois_encours = _mois_en_cours()
            idx = (
                ordre.index(mois_encours)
                if mois_encours in ordre
                else len(ordre)
            )
            impayes = [
                m for m in ordre[:idx]
                if _norm(m) not in payes
            ]
            if not impayes:
                continue
            ecolage = ecolage_par_classe.get(
                e.get("classe_id"), 0.0
            )
            dates = [
                p.get("date_paiement") for p in pays
                if p.get("date_paiement")
            ]
            obs = ""
            for p in pays:
                if p.get("observation"):
                    obs = p["observation"]
            recouverts = 0
            rv = ""
            for p in pays:
                if p.get("rendez_vous"):
                    rv = p["rendez_vous"]
            rappel = par_rappel.get(
                (sid, e.get("school_year_id"))
            )
            if rappel:
                recouverts = int(
                    rappel.get("nb_mois_recouverts") or 0
                )
                rv = rappel.get("rendez_vous") or rv
                obs = rappel.get("observation") or obs
            lignes.append({
                "id": sid,
                "matricule": str(e.get("matricule") or ""),
                "nom": " ".join(
                    x for x in [
                        e.get("nom") or "",
                        e.get("prenom") or "",
                    ] if x
                ) or str(sid),
                "classe": _classe_nom(e),
                "annee": _annee_nom(e),
                "annee_id": e.get("school_year_id"),
                "tel": (e.get("telephoneparenta") or ""
                        or e.get("telephoneparentb") or ""),
                "ecolage": ecolage,
                "total": (
                    ecolage * len(impayes)
                ),  # Écolage mensuel x Mois non payés
                "date": max(dates) if dates else "",
                "impayes": len(impayes),
                "impayes_liste": impayes,
                "rv": (
                    QDate.fromString(
                        rv[:10], "yyyy-MM-dd"
                    ).toString("dd-MM-yyyy")
                    if rv else ""
                ),
                "recouverts": recouverts,
                "obs": obs,
            })

        self.eleves_lignes = lignes
        self.appliquer_filtres()

    def _remplir_annees(self, annees):
        self.filtre_annee.blockSignals(True)
        courant = self.filtre_annee.currentData()
        self.filtre_annee.clear()
        self.filtre_annee.addItem("Toutes les années", None)
        for a in annees:
            if not isinstance(a, dict):
                continue
            aid = a.get("id")
            lib = (a.get("libelle") or a.get("annee")
                   or a.get("nom") or str(aid))
            self.filtre_annee.addItem(str(lib), aid)
        if courant is not None:
            idx = self.filtre_annee.findData(courant)
            if idx >= 0:
                self.filtre_annee.setCurrentIndex(idx)
        self.filtre_annee.blockSignals(False)

    def appliquer_filtres(self):
        mat = self.filtre_matricule.text().strip().lower()
        mois = self.filtre_mois.currentText()
        annee_id = self.filtre_annee.currentData()
        affiches = []
        for l in self.eleves_lignes:
            if mat and mat not in l["matricule"].lower():
                continue
            if mois != "Tous les mois" and (
                mois not in l["impayes_liste"]
            ):
                continue
            if annee_id is not None and (
                l["annee_id"] != annee_id
            ):
                continue
            affiches.append(l)

        self.lignes_affichees = affiches
        total_global = sum(
            l["total"] for l in self.eleves_lignes
        )
        total_filtre = sum(l["total"] for l in affiches)
        self.label_total.setText(
            "Total de Recouvrement : "
            f"{total_global:.0f} KMF"
            f" | Filtré : {total_filtre:.0f} KMF"
        )
        self.label_compteur.setText(
            f"Élèves non payés : {len(self.eleves_lignes)}"
            f" | Filtrés : {len(affiches)}"
        )

        self.table.setRowCount(len(affiches))
        for r, l in enumerate(affiches):
            vals = [
                l["matricule"], l["nom"], l["classe"],
                l["annee"], l["tel"],
                f"{l['ecolage']:.0f} KMF",
                f"{l['total']:.0f} KMF",
                l["date"] or "—",
                str(l["impayes"]),
                l["rv"] or "",
                l["obs"] or "",
            ]
            au_jour = QDate.currentDate()
            rv_proche = False
            if l["rv"]:
                d_rv = QDate.fromString(
                    l["rv"][:10], "yyyy-MM-dd"
                )
                rv_proche = (
                    d_rv.isValid()
                    and 0 <= au_jour.daysTo(d_rv) < 3
                )
            if l["impayes"] == 0:
                couleur = QColor("#dcfce7")
            elif rv_proche:
                couleur = QColor("#fed7aa")
            elif l.get("recouverts", 0) > 0:
                couleur = QColor("#fef9c3")
            else:
                couleur = None
            for c, v in enumerate(vals):
                item = QTableWidgetItem(str(v))
                item.setTextAlignment(Qt.AlignCenter)
                if couleur is not None:
                    item.setBackground(couleur)
                self.table.setItem(r, c, item)

    def _modifier(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.lignes_affichees):
            QMessageBox.warning(
                self, "Recouvrement",
                "Sélectionnez d'abord un élève dans la table."
            )
            return
        ligne = self.lignes_affichees[row]

        dialog = QDialog(self)
        dialog.setWindowTitle(
            "Modifier — " + ligne["nom"]
        )
        form = QFormLayout(dialog)
        combo = QComboBox()
        combo.addItem("")
        combo.addItem("Payé")
        date_rv = QDateEdit()
        date_rv.setCalendarPopup(True)
        date_rv.setDate(QDate.currentDate())
        obs = QLineEdit()
        form.addRow("Statut", combo)
        form.addRow("Rendez-vous", date_rv)
        form.addRow("Observation", obs)
        boutons = QHBoxLayout()
        ok = QPushButton("Enregistrer")
        annuler = QPushButton("Annuler")
        annuler.clicked.connect(dialog.reject)
        boutons.addWidget(ok)
        boutons.addWidget(annuler)
        form.addRow(boutons)

        def enregistrer():
            if combo.currentText() != "Payé":
                QMessageBox.warning(
                    self, "Recouvrement",
                    "Sélectionnez « Payé »."
                )
                return
            ordre = [
                "Septembre", "Octobre", "Novembre", "Décembre",
                "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
            ]
            mois_encours = _mois_en_cours()
            idx = (
                ordre.index(mois_encours)
                if mois_encours in ordre
                else len(ordre)
            )
            n = max(0, idx - ligne["impayes"])
            try:
                self.api_client.request(
                    "POST",
                    "/api/recouvrement/save-recall",
                    json={
                        "student_id": ligne["id"],
                        "school_year_id":
                            self._annee_id(ligne),
                        "nb_mois_recouverts": n,
                        "rendez_vous":
                            date_rv.date().toString(
                                "yyyy-MM-dd"
                            ),
                        "observation": obs.text().strip(),
                    },
                )
                dialog.accept()
                self.charger()
            except Exception as e:
                QMessageBox.warning(
                    self, "Recouvrement",
                    "Enregistrement impossible.\n\n" + str(e)
                )
        ok.clicked.connect(enregistrer)
        dialog.exec()

    def _annee_id(self, ligne):
        try:
            eleves = self._charger_tous_les_eleves()
            for e in eleves:
                if (isinstance(e, dict)
                        and e.get("id") == ligne["id"]):
                    return e.get("school_year_id")
        except Exception:
            pass
        return None
