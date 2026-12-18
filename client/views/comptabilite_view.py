# -*- coding: utf-8 -*-
"""Module Comptabilite - SYSCOHADA.

Onglets : Recettes, Depenses, Achats, Journal comptable, Comptes de
resultat, Ecritures, Immobilisations, Amortissements, Chiffre d'affaires,
Bilan, Etats financiers, Rapports financiers.
"""
from datetime import date, timedelta

from PySide6.QtCore import Qt, Signal
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtGui import QColor, QTextDocument
from PySide6.QtWidgets import (
    QComboBox, QDateEdit, QDoubleSpinBox, QFileDialog, QFormLayout,
    QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QPushButton, QTabWidget, QTableWidget,
        QMessageBox,
    QTableWidgetItem, QVBoxLayout, QWidget,
)

# Endpoint des paiements Scolarite (Tresorerie).
# A ajuster ici si votre API utilise un autre chemin.
ENDPOINT_PAIEMENTS = "/api/student-payments"

# Comptes SYSCOHADA utilises pour le journal
COMPTES = {
    "caisse": ("571", "Caisse"),
    "ventes": ("701", "Ventes de marchandises"),
    "scolarite": ("702", "Recettes scolaires"),
    "transport": ("703", "Recettes transport"),
    "achats": ("601", "Achats de marchandises"),
    "carburant": ("605", "Carburant"),
    "mecanique": ("615", "Entretien et reparations"),
    "assurance": ("616", "Assurances"),
    "visite": ("617", "Visites techniques"),
    "personnel": ("661", "Charges de personnel"),
}


class ComptabiliteView(QWidget):
    back_requested = Signal()

    def __init__(self, api_client, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.immobilisations = []
        self._construire_ui()

    # ---------------- UI ----------------
    def _construire_ui(self):
        layout = QVBoxLayout(self)

        entete = QHBoxLayout()
        btn_retour = QPushButton("< Retour")
        btn_retour.clicked.connect(self.back_requested.emit)
        entete.addWidget(btn_retour)
        entete.addWidget(QLabel("<h2>Comptabilite - SYSCOHADA</h2>"))
        entete.addStretch()
        btn_supprimer = QPushButton("Supprimer")
        btn_supprimer.clicked.connect(self.on_supprimer_depense)
        entete.addWidget(btn_supprimer)
        entete.addWidget(QLabel("Periode :"))
        self.combo_periode = QComboBox()
        self.combo_periode.addItems(
            ["Journalier", "Hebdomadaire", "Mensuel", "Annuel"]
        )
        self.combo_periode.currentIndexChanged.connect(self.actualiser)
        entete.addWidget(self.combo_periode)
        btn_actualiser = QPushButton("Actualiser")
        btn_actualiser.clicked.connect(self.actualiser)
        entete.addWidget(btn_actualiser)
        btn_csv = QPushButton("Exporter CSV")
        btn_csv.clicked.connect(self._exporter_csv)
        entete.addWidget(btn_csv)
        btn_pdf = QPushButton("Exporter PDF")
        btn_pdf.clicked.connect(self._exporter_pdf)
        entete.addWidget(btn_pdf)
        layout.addLayout(entete)

        self.onglets = QTabWidget()
        self.tabs = {}
        definitions = [
            ("recettes", "Recettes",
             ["Date", "Source", "Libelle", "Montant (KMF)"]),
            ("depenses", "Depenses",
             ["Date", "Source", "Libelle", "Montant (KMF)"]),
            ("achats", "Achats",
             ["Date", "Article", "Source", "Quantite",
              "Prix unitaire", "Montant total"]),
            ("journal", "Journal comptable",
             ["Date", "Piece", "Compte debit", "Compte credit",
              "Libelle", "Montant"]),
            ("resultat", "Comptes de resultat",
             ["Rubrique", "Montant (KMF)"]),
            ("ecritures", "Ecritures",
             ["Date", "Journal", "Compte", "Libelle", "Debit", "Credit"]),
            ("ca", "Chiffre d'affaires",
             ["Date", "Produit", "Source", "Montant (KMF)"]),
            ("bilan", "Bilan", ["Rubrique", "Montant (KMF)"]),
            ("etats", "Etats financiers",
             ["Etat", "Rubrique", "Montant (KMF)"]),
            ("rapports", "Rapports financiers", ["Indicateur", "Valeur"]),
        ]
        for cle, titre, colonnes in definitions:
            table = self._table(colonnes)
            self.tabs[cle] = table
            self.onglets.addTab(table, titre)

        # Onglet Immobilisations : formulaire + table
        self.onglets.addTab(self._onglet_immobilisations(),
                            "Immobilisations")
        # Onglet Amortissements : table calculee
        self.tabs["amortissements"] = self._table(
            ["Libelle", "Valeur (KMF)", "Duree (ans)", "Annuite",
             "Cumul", "VNC"]
        )
        self.onglets.addTab(self.tabs["amortissements"], "Amortissements")
        self.onglets.addTab(self._onglet_synthese(), "Synthse mensuelle")

        layout.addWidget(self.onglets)
        self.lbl_statut = QLabel("Pret.")
        layout.addWidget(self.lbl_statut)
        self.actualiser()

    def _table(self, colonnes):
        table = QTableWidget()
        table.setColumnCount(len(colonnes))
        table.setHorizontalHeaderLabels(colonnes)
        table.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        table.setEditTriggers(QTableWidget.NoEditTriggers)
        return table

    def _onglet_immobilisations(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        form = QFormLayout()
        self.input_imm_libelle = QLineEdit()
        self.input_imm_date = QDateEdit()
        self.input_imm_date.setCalendarPopup(True)
        self.input_imm_date.setDisplayFormat("dd/MM/yyyy")
        self.input_imm_valeur = QDoubleSpinBox()
        self.input_imm_valeur.setRange(0, 1000000000)
        self.input_imm_valeur.setSuffix(" KMF")
        self.input_imm_duree = QDoubleSpinBox()
        self.input_imm_duree.setRange(1, 50)
        self.input_imm_duree.setValue(5)
        form.addRow("Libelle :", self.input_imm_libelle)
        form.addRow("Date d'acquisition :", self.input_imm_date)
        form.addRow("Valeur d'acquisition :", self.input_imm_valeur)
        form.addRow("Duree d'utilite (annees) :", self.input_imm_duree)
        layout.addLayout(form)

        boutons = QHBoxLayout()
        boutons.addStretch()
        btn = QPushButton("Ajouter l'immobilisation")
        btn.clicked.connect(self.on_ajouter_immobilisation)
        boutons.addWidget(btn)
        layout.addLayout(boutons)

        self.tabs["immobilisations"] = self._table(
            ["Date acquisition", "Libelle", "Valeur (KMF)",
             "Duree (annees)", "Valeur nette comptable"]
        )
        layout.addWidget(self.tabs["immobilisations"])
        return widget

    # ---------------- Utilitaires ----------------

    def _onglet_synthese(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        barre = QHBoxLayout()
        btn_export = QPushButton("Exporter en CSV (Excel)")
        btn_export.clicked.connect(self._exporter_synthese)
        barre.addWidget(btn_export)
        barre.addStretch()
        layout.addLayout(barre)
        self.table_synthese = QTableWidget()
        self.table_synthese.setColumnCount(4)
        self.table_synthese.setHorizontalHeaderLabels([
            "Mois",
            "Total Dpenses (KMF)",
            "Total Recettes (KMF)",
            "Solde (KMF)",
        ])
        self.table_synthese.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(self.table_synthese)
        self._remplir_synthese()
        return widget

    def _donnees_synthese(self):
        donnees = {}

        def ajouter(date_txt, montant, depense):
            mois = str(date_txt or "")[:7]
            if not mois:
                return
            donnees.setdefault(mois, [0.0, 0.0])
            if depense:
                donnees[mois][0] += float(montant or 0)
            else:
                donnees[mois][1] += float(montant or 0)

        for p in self._get(ENDPOINT_PAIEMENTS, []):
            ajouter(p.get("date_paiement"), p.get("montant"), False)
        for v in self._get("/api/boutique/ventes", []):
            ajouter(v.get("date_operation"), v.get("montant"), False)
        for p in self._get("/api/transport/paiements", []):
            ajouter(p.get("date_paiement"), p.get("montant"), False)
        for s in self._get("/api/boutique/stock", []):
            ajouter(s.get("date_enregistrement"), s.get("montant_total"), True)
        for b in self._get("/api/transport/buses", []):
            ajouter(b.get("date_operation_assurance"), b.get("frais_assurance"), True)
            ajouter(b.get("date_operation_visite"), b.get("frais_visite"), True)
        for x in self._get("/api/transport/carburants", []):
            ajouter(x.get("derniere_recharge"), x.get("montant_carburant"), True)
        for x in self._get("/api/transport/mecaniques", []):
            total = (
                float(x.get("frais_mecanicien") or 0)
                + float(x.get("quantite_piece") or 0)
                * float(x.get("prix_unitaire") or 0)
            )
            ajouter(x.get("date_intervention"), total, True)
        paiements = self._get("/api/payroll/paiements-salaire", [])
        if paiements:
            dernier = max(
                paiements,
                key=lambda p: str(p.get("date_paiement") or "")
            )
            ajouter(dernier.get("date_paiement"), dernier.get("montant_total"), True)
        for p in self._get("/api/produits-enoumeco", []):
            ajouter(p.get("date_enregistrement"), p.get("montant_total"), True)
        return donnees

    def _remplir_synthese(self):
        if not hasattr(self, "table_synthese"):
            return
        donnees = self._donnees_synthese()
        self.table_synthese.setRowCount(0)
        for mois in sorted(donnees):
            dep, rec = donnees[mois]
            solde = rec - dep
            row = self.table_synthese.rowCount()
            self.table_synthese.insertRow(row)
            valeurs = [
                mois,
                f"{dep:,.2f}",
                f"{rec:,.2f}",
                f"{solde:,.2f}",
            ]
            for col, val in enumerate(valeurs):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignCenter)
                if col == 3:
                    item.setForeground(
                        QColor("#1a7a2e") if solde >= 0 else QColor("#c0392b")
                    )
                self.table_synthese.setItem(row, col, item)

    def _exporter_synthese(self):
        chemin, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter la synthese mensuelle",
            "synthese_mensuelle.csv",
            "CSV (*.csv)",
        )
        if not chemin:
            return
        import csv
        with open(chemin, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f, delimiter=";")
            writer.writerow([
                "Mois",
                "Total Depenses (KMF)",
                "Total Recettes (KMF)",
                "Solde (KMF)",
            ])
            for row in range(self.table_synthese.rowCount()):
                writer.writerow([
                    self.table_synthese.item(row, col).text()
                    if self.table_synthese.item(row, col) else ""
                    for col in range(4)
                ])
        QMessageBox.information(
            self, "Synthese",
            "Synthese mensuelle exportee :\n" + chemin
        )

    def _periode(self):
        choix = self.combo_periode.currentText()
        aujourd = date.today()
        if choix == "Journalier":
            return aujourd, aujourd
        if choix == "Hebdomadaire":
            debut = aujourd - timedelta(days=aujourd.weekday())
            return debut, aujourd
        if choix == "Mensuel":
            return aujourd.replace(day=1), aujourd
        return date(aujourd.year, 1, 1), aujourd

    def _dans_periode(self, valeur):
        txt = str(valeur or "")[:10]
        if not txt:
            return False
        try:
            an, mois, jour = txt.split("-")
            d = date(int(an), int(mois), int(jour))
        except Exception:
            return False
        debut, fin = self._periode()
        return debut <= d <= fin

    @staticmethod
    def _fmt(v):
        try:
            v = float(v or 0)
        except Exception:
            v = 0
        return f"{int(v):,} KMF".replace(",", " ") if v else ""

    def _get(self, endpoint, defaut):
        try:
            data = self.api_client.request(
                "GET", endpoint, authenticated=True
            )
            if isinstance(data, dict):
                data = (
                    data.get("items")
                    or data.get("data")
                    or data.get("results")
                    or []
                )
            return data if isinstance(data, list) else defaut
        except Exception:
            return defaut

    def _remplir(self, cle, lignes):
        table = self.tabs[cle]
        table.setRowCount(0)
        for ligne in lignes:
            r = table.rowCount()
            table.insertRow(r)
            for col, val in enumerate(ligne):
                item = QTableWidgetItem(str(val))
                item.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)
                table.setItem(r, col, item)

    # ---------------- Immobilisations ----------------
    def on_ajouter_immobilisation(self):
        libelle = self.input_imm_libelle.text().strip()
        if not libelle:
            QMessageBox.warning(
                self, "Immobilisation", "Saisissez un libelle."
            )
            return
        self.immobilisations.append({
            "libelle": libelle,
            "date": self.input_imm_date.date().toString("yyyy-MM-dd"),
            "valeur": self.input_imm_valeur.value(),
            "duree": int(self.input_imm_duree.value()),
        })
        self.input_imm_libelle.clear()
        self.actualiser()



    def on_supprimer_depense(self):
        table = self.tabs.get("depenses")
        if table is None:
            return
        row = table.currentRow()
        if row < 0:
            QMessageBox.warning(
                self, "Suppression",
                "Veuillez selectionner une depense dans la table."
            )
            return
        donnees = getattr(self, "_depenses_data", [])
        if row >= len(donnees):
            QMessageBox.warning(
                self, "Suppression",
                "Impossible de retrouver la depense selectionnee."
            )
            return
        dep = donnees[row]
        dep_id = dep.get("id")
        endpoint = dep.get("endpoint")
        if not dep_id or not endpoint:
            QMessageBox.warning(
                self, "Suppression",
                "Cette depense ne peut pas etre supprimee (source inconnue)."
            )
            return
        if endpoint == "/api/transport/buses":
            reponse2 = QMessageBox.question(
                self, "Attention",
                "Supprimer cette ligne supprimera le BUS ENTIER "
                "(assurance, visite, et toutes les donnees liees).\n"
                "Voulez-vous vraiment continuer ?",
                QMessageBox.Yes | QMessageBox.No,
            )
            if reponse2 != QMessageBox.Yes:
                return
        reponse = QMessageBox.question(
            self, "Confirmation",
            "Voulez-vous vraiment supprimer cette dépense ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return
        try:
            self.api_client.request(
                "DELETE",
                f"{endpoint}/{dep_id}",
                authenticated=True,
            )
            print("[OK] Depense supprimee :", endpoint, dep_id)
        except Exception as e:
            print("[ERREUR] Suppression depense :", e)
            QMessageBox.warning(
                self, "Erreur",
                "Impossible de supprimer la depense : " + str(e)
            )
            return
        if hasattr(self, "actualiser"):
            self.actualiser()

    def _lignes_immobilisations(self):
        lignes = []
        for imm in self.immobilisations:
            vnc = imm["valeur"]
            lignes.append([
                imm["date"], imm["libelle"], self._fmt(imm["valeur"]),
                imm["duree"], self._fmt(vnc),
            ])
        return lignes

    def _lignes_amortissements(self):
        lignes = []
        for imm in self.immobilisations:
            annuite = imm["valeur"] / imm["duree"] if imm["duree"] else 0
            annees = (date.today() - date.fromisoformat(imm["date"])).days / 365
            cumul = min(annuite * annees, imm["valeur"])
            vnc = imm["valeur"] - cumul
            lignes.append([
                imm["libelle"], self._fmt(imm["valeur"]), imm["duree"],
                self._fmt(annuite), self._fmt(cumul), self._fmt(vnc),
            ])
        return lignes

    # ---------------- Donnees ----------------
    def _ajouter_ligne_total(self, cle, col_libelle, col_montant, total):
        table = self.tabs[cle]
        ligne = [""] * table.columnCount()
        ligne[col_libelle] = "TOTAL"
        ligne[col_montant] = self._fmt(total)
        row = table.rowCount()
        table.insertRow(row)
        for col, val in enumerate(ligne):
            table.setItem(
                row, col,
                QTableWidgetItem(val)
            )

    def _recettes(self):
        lignes = []
        choix = self.combo_periode.currentText()
        date_periode = str(self._periode()[1])
        # Scolarite : recettes journalieres / mensuelles / annuelles
        total_scolarite = sum(
            float(p.get("montant") or 0)
            for p in self._get(ENDPOINT_PAIEMENTS, [])
            if self._dans_periode(p.get("date_paiement"))
        )
        if total_scolarite:
            lignes.append({
                "date": date_periode,
                "source": "Scolarite",
                "libelle": f"Recette {choix.lower()}",
                "montant": total_scolarite,
                "compte": "scolarite",
            })
        # Boutique : recette enregistree
        total_boutique = sum(
            float(v.get("montant") or 0)
            for v in self._get("/api/boutique/ventes", [])
            if self._dans_periode(v.get("date_operation"))
        )
        if total_boutique:
            lignes.append({
                "date": date_periode,
                "source": "Boutique",
                "libelle": "Recette enregistree",
                "montant": total_boutique,
                "compte": "ventes",
            })
        # Transport : total abonnement
        total_transport = sum(
            float(s.get("total_abonnement") or 0)
            for s in self._get("/api/transport/situation-financiere", [])
        )
        if total_transport:
            lignes.append({
                "date": date_periode,
                "source": "Transport",
                "libelle": "Total Abonnement",
                "montant": total_transport,
                "compte": "transport",
            })
        return lignes

    def _depenses(self):
        lignes = []
        date_periode = str(self._periode()[1])
        # Boutique : total achat des ventes
        stocks = {
            str(s.get("produit") or ""): float(s.get("prix_achat") or 0)
            for s in self._get("/api/boutique/stock", [])
        }
        total_achat = sum(
            float(v.get("quantite_vendue") or 0)
            * stocks.get(
                str(v.get("produit") or ""), 0.0
            )
            for v in self._get("/api/boutique/ventes", [])
            if self._dans_periode(v.get("date_operation"))
        )
        if total_achat:
            lignes.append({
                "date": date_periode,
                "source": "Boutique",
                "libelle": "Total Achat (KMF)",
                "montant": total_achat,
                "compte": "achats",
            })
        # Transport : assurance + visite, carburant, mecanique
        situation = self._get("/api/transport/situation-financiere", [])
        total_assurance = sum(
            float(s.get("total_assurance_visite") or 0)
            for s in situation
        )
        total_carburant = sum(
            float(s.get("total_carburant") or 0)
            for s in situation
        )
        total_mecanique = sum(
            float(s.get("total_mecanique") or 0)
            for s in situation
        )
        if total_assurance:
            lignes.append({
                "date": date_periode,
                "source": "Transport",
                "libelle": "Total Assurance + Visite",
                "montant": total_assurance,
                "compte": "assurance",
            })
        if total_carburant:
            lignes.append({
                "date": date_periode,
                "source": "Transport",
                "libelle": "Total Carburant",
                "montant": total_carburant,
                "compte": "carburant",
            })
        if total_mecanique:
            lignes.append({
                "date": date_periode,
                "source": "Transport",
                "libelle": "Total Mecanique",
                "montant": total_mecanique,
                "compte": "mecanique",
            })
        # Paie : total salaire net (derniere edition)
        paiements = [
            p for p in self._get(
                "/api/payroll/paiements-salaire", []
            )
            if self._dans_periode(p.get("date_paiement"))
        ]
        total_salaires = 0.0
        if paiements:
            dernier = max(
                paiements,
                key=lambda p: str(p.get("date_paiement") or "")
            )
            total_salaires = float(
                dernier.get("montant_total") or 0
            )
        if total_salaires:
            lignes.append({
                "date": date_periode,
                "source": "Paie",
                "libelle": "Total Salaire Net",
                "montant": total_salaires,
                "compte": "personnel",
            })
        # Administration : produits enoumeco (TOTAL)
        total_produits = sum(
            float(p.get("montant_total") or 0)
            for p in self._get("/api/produits-enoumeco", [])
        )
        if total_produits:
            lignes.append({
                "date": date_periode,
                "source": "Administration",
                "libelle": "Produits Enoumeco (TOTAL)",
                "montant": total_produits,
                "compte": "achats",
            })
        return lignes

    # ---------------- Actualisation ----------------
    def actualiser(self):
        if hasattr(self, "table_synthese"):
            self._remplir_synthese()
        recettes = self._recettes()
        depenses = self._depenses()
        self._depenses_data = depenses

        self._remplir("recettes", [
            [r["date"], r["source"], r["libelle"], self._fmt(r["montant"])]
            for r in recettes
        ])
        if recettes:
            self._ajouter_ligne_total(
                "recettes", 2, 3,
                sum(
                    r["montant"] for r in recettes
                )
            )
        self._remplir("depenses", [
            [d["date"], d["source"], d["libelle"], self._fmt(d["montant"])]
            for d in depenses
        ])
        if depenses:
            self._ajouter_ligne_total(
                "depenses", 2, 3,
                sum(
                    d["montant"] for d in depenses
                )
            )

        achats = []
        # Boutique Scolaire : Approvisionnement
        for s in self._get("/api/boutique/stock", []):
            if self._dans_periode(s.get("date_enregistrement")):
                achats.append([
                    str(s.get("date_enregistrement") or "")[:10],
                    s.get("produit") or "Approvisionnement",
                    str(s.get("quantite") or ""),
                    self._fmt(s.get("prix_achat")),
                    self._fmt(s.get("montant_total")),
                    "Boutique Scolaire",
                ])
        # Transport : Assurance et Visite
        for b in self._get("/api/transport/buses", []):
            if self._dans_periode(b.get("date_operation_assurance")):
                achats.append([
                    str(b.get("date_operation_assurance") or "")[:10],
                    "Assurance bus",
                    "",
                    "",
                    self._fmt(b.get("frais_assurance")),
                    "Transport - Assurance",
                ])
            if self._dans_periode(b.get("date_operation_visite")):
                achats.append([
                    str(b.get("date_operation_visite") or "")[:10],
                    "Visite technique bus",
                    "",
                    "",
                    self._fmt(b.get("frais_visite")),
                    "Transport - Visite",
                ])
        # Transport : Carburant
        for x in self._get("/api/transport/carburants", []):
            if self._dans_periode(x.get("derniere_recharge")):
                achats.append([
                    str(x.get("derniere_recharge") or "")[:10],
                    "Carburant bus",
                    "",
                    "",
                    self._fmt(x.get("montant_carburant")),
                    "Transport - Carburant",
                ])
        # Administration : Produits Enoumeco
        for p in self._get("/api/produits-enoumeco", []):
            if self._dans_periode(p.get("date_enregistrement")):
                achats.append([
                    str(p.get("date_enregistrement") or "")[:10],
                    p.get("nom") or "Produit Enoumeco",
                    str(p.get("quantite") or ""),
                    self._fmt(p.get("prix_achat")),
                    self._fmt(p.get("montant_total")),
                    "Administration - Produits Enoumeco",
                ])
        achats = [
            r[:2] + [r[5]] + r[2:5]
            for r in achats
        ]
        self._remplir("achats", achats)
        total_achats = (
            sum(
                float(s.get("montant_total") or 0)
                for s in self._get(
                    "/api/boutique/stock", []
                )
                if self._dans_periode(s.get("date_enregistrement"))
            )
            + sum(
                float(b.get("frais_assurance") or 0)
                for b in self._get(
                    "/api/transport/buses", []
                )
                if self._dans_periode(b.get("date_operation_assurance"))
            )
            + sum(
                float(b.get("frais_visite") or 0)
                for b in self._get(
                    "/api/transport/buses", []
                )
                if self._dans_periode(b.get("date_operation_visite"))
            )
            + sum(
                float(x.get("montant_carburant") or 0)
                for x in self._get(
                    "/api/transport/carburants", []
                )
                if self._dans_periode(x.get("derniere_recharge"))
            )
            + sum(
                float(p.get("montant_total") or 0)
                for p in self._get(
                    "/api/produits-enoumeco", []
                )
                if self._dans_periode(p.get("date_enregistrement"))
            )
        )
        if achats:
            self._ajouter_ligne_total(
                "achats", 1, 5, total_achats
            )

        total_recettes_ca = sum(
            r["montant"] for r in recettes
        )
        total_depenses_ca = sum(
            d["montant"] for d in depenses
        )
        lignes_ca = [
            [r["date"], r["libelle"], r["source"], self._fmt(r["montant"])]
            for r in recettes
        ]
        if depenses:
            lignes_ca.append([
                str(self._periode()[1]),
                "TOTAL Depense",
                "",
                self._fmt(total_depenses_ca),
            ])
        lignes_ca.append([
            str(self._periode()[1]),
            "TOTAL",
            "",
            self._fmt(total_recettes_ca - total_depenses_ca),
        ])
        self._remplir("ca", lignes_ca)

        # Journal : une ligne par operation
        journal = []
        for r in recettes:
            debit = COMPTES["caisse"]
            credit = COMPTES[r["compte"]]
            journal.append([
                r["date"], "BAN", debit[0], credit[0],
                r["libelle"], self._fmt(r["montant"]),
            ])
        for d in depenses:
            debit = COMPTES[d["compte"]]
            credit = COMPTES["caisse"]
            journal.append([
                d["date"], "BAN", debit[0], credit[0],
                d["libelle"], self._fmt(d["montant"]),
            ])
        self._remplir("journal", journal)

        # Ecritures : double partie
        ecritures = []
        for r in recettes:
            debit = COMPTES["caisse"]
            credit = COMPTES[r["compte"]]
            ecritures += [
                [r["date"], "BAN", debit[0], debit[1], r["libelle"],
                 self._fmt(r["montant"]), ""],
                [r["date"], "BAN", credit[0], credit[1], r["libelle"],
                 "", self._fmt(r["montant"])],
            ]
        for d in depenses:
            debit = COMPTES[d["compte"]]
            credit = COMPTES["caisse"]
            ecritures += [
                [d["date"], "BAN", debit[0], debit[1], d["libelle"],
                 self._fmt(d["montant"]), ""],
                [d["date"], "BAN", credit[0], credit[1], d["libelle"],
                 "", self._fmt(d["montant"])],
            ]
        self._remplir("ecritures", ecritures)

        # Compte de resultat
        total_recettes = sum(r["montant"] for r in recettes)
        total_depenses = sum(d["montant"] for d in depenses)
        resultat = total_recettes - total_depenses
        self._remplir("resultat", [
            ["Produits (recettes)", self._fmt(total_recettes)],
            ["Charges (depenses)", self._fmt(total_depenses)],
            ["RESULTAT", self._fmt(resultat)],
        ])

        # Immobilisations / Amortissements
        self._remplir("immobilisations", self._lignes_immobilisations())
        self._remplir("amortissements", self._lignes_amortissements())

        # Cumuls depuis le debut (toutes dates)
        recettes_cumul = (
            sum(float(p.get("montant") or 0) for p in self._get(ENDPOINT_PAIEMENTS, []))
            + sum(float(v.get("montant") or 0) for v in self._get(
                "/api/boutique/ventes", []
            ))
            + sum(float(p.get("montant") or 0) for p in self._get(
                "/api/transport/paiements", []
            ))
        )
        paiements_cumul = self._get(
            "/api/payroll/paiements-salaire", []
        )
        salaire_cumul = (
            float(max(
                paiements_cumul,
                key=lambda p: str(p.get("date_paiement") or "")
            ).get("montant_total") or 0)
            if paiements_cumul else 0.0
        )
        depenses_cumul = (
            sum(float(s.get("montant_total") or 0) for s in self._get(
                "/api/boutique/stock", []
            ))
            + sum(
                float(b.get("frais_assurance") or 0)
                + float(b.get("frais_visite") or 0)
                for b in self._get(
                    "/api/transport/buses", []
                )
            )
            + sum(float(x.get("montant_carburant") or 0) for x in self._get(
                "/api/transport/carburants", []
            ))
            + sum(
                float(x.get("frais_mecanicien") or 0)
                + float(x.get("quantite_piece") or 0)
                * float(x.get("prix_unitaire") or 0)
                for x in self._get(
                    "/api/transport/mecaniques", []
                )
            )
            + salaire_cumul
            + sum(float(p.get("montant_total") or 0) for p in self._get(
                "/api/produits-enoumeco", []
            ))
        )
        immo_brut = sum(
            i["valeur"] for i in self.immobilisations
        )
        immo_amort = sum(
            min(
                (i["valeur"] / i["duree"])
                * ((date.today() - date.fromisoformat(i["date"])).days / 365),
                i["valeur"],
            )
            for i in self.immobilisations if i["duree"]
        )
        tresorerie = (
            recettes_cumul - depenses_cumul
        )
        self._remplir("bilan", [
            ["ACTIF", ""],
            ["Immobilisations brutes", self._fmt(immo_brut)],
            ["Amortissements", self._fmt(-immo_amort)],
            ["Immobilisations nettes", self._fmt(immo_brut - immo_amort)],
            ["Tresorerie", self._fmt(tresorerie)],
            ["PASSIF", ""],
            ["Capital", self._fmt(immo_brut)],
            ["Resultat de l'exercice", self._fmt(resultat)],
        ])

        self._remplir("etats", [
            ["Compte de resultat", "Produits", self._fmt(total_recettes)],
            ["Compte de resultat", "Charges", self._fmt(total_depenses)],
            ["Compte de resultat", "Resultat", self._fmt(resultat)],
            ["Bilan", "Tresorerie", self._fmt(tresorerie)],
            ["Bilan", "Immobilisations nettes",
             self._fmt(immo_brut - immo_amort)],
        ])

        self._remplir("rapports", [
            ["Total recettes", self._fmt(total_recettes)],
            ["Total depenses", self._fmt(total_depenses)],
            ["Resultat", self._fmt(resultat)],
            ["Chiffre d'affaires (toutes recettes)", self._fmt(total_recettes)],
            ["Tresorerie nette", self._fmt(tresorerie)],
        ])

        self.lbl_statut.setText(
            f"Periode : {self.combo_periode.currentText()} | "
            f"Recettes : {len(recettes)} | Depenses : {len(depenses)}"
        )


    # ---------------- Exports ----------------
    def _onglet_courant(self):
        widget = self.onglets.currentWidget()
        for cle, table in self.tabs.items():
            if table is widget:
                return cle, table
        return None, None

    def _donnees_onglet(self, table):
        colonnes = [
            table.horizontalHeaderItem(i).text()
            for i in range(table.columnCount())
        ]
        lignes = []
        for r in range(table.rowCount()):
            lignes.append([
                table.item(r, col).text() if table.item(r, col) else ""
                for col in range(table.columnCount())
            ])
        return colonnes, lignes

    def _exporter_csv(self):
        cle, table = self._onglet_courant()
        if table is None:
            QMessageBox.information(
                self, "Export", "Selectionnez un onglet exportable."
            )
            return
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Exporter en CSV",
            f"comptabilite_{cle}.csv", "Fichiers CSV (*.csv)"
        )
        if not chemin:
            return
        colonnes, lignes = self._donnees_onglet(table)
        try:
            with open(chemin, "w", encoding="utf-8-sig", newline="") as f:
                f.write(";".join(colonnes) + "\n")
                for ligne in lignes:
                    f.write(";".join(ligne) + "\n")
            QMessageBox.information(
                self, "Export", f"Export CSV termine :\n{chemin}"
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Export", "Impossible d'exporter.\n\n" + str(error)
            )

    def _exporter_pdf(self):
        cle, table = self._onglet_courant()
        if table is None:
            QMessageBox.information(
                self, "Export", "Selectionnez un onglet exportable."
            )
            return
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Exporter en PDF",
            f"comptabilite_{cle}.pdf", "Fichiers PDF (*.pdf)"
        )
        if not chemin:
            return
        colonnes, lignes = self._donnees_onglet(table)
        lignes_html = "".join(
            "<tr>" + "".join(f"<td>{v}</td>" for v in ligne) + "</tr>"
            for ligne in lignes
        )
        entete_html = "".join(f"<th>{col}</th>" for col in colonnes)
        html = (
            "<h2>Comptabilite - "
            + self.onglets.tabText(self.onglets.currentIndex())
            + "</h2>"
            "<p>Periode : " + self.combo_periode.currentText() + "</p>"
            "<table border='1' cellspacing='0' "
            "style='border-collapse:collapse;'>"
            "<tr>" + entete_html + "</tr>" + lignes_html + "</table>"
        )
        try:
            document = QTextDocument()
            document.setHtml(html)
            imprimante = QPrinter(QPrinter.HighResolution)
            imprimante.setOutputFormat(QPrinter.PdfFormat)
            imprimante.setOutputFileName(chemin)
            document.print_(imprimante)
            QMessageBox.information(
                self, "Export", f"Export PDF termine :\n{chemin}"
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Export", "Impossible d'exporter.\n\n" + str(error)
            )



