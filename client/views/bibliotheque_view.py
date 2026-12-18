# -*- coding: utf-8 -*-
from datetime import date

from PySide6.QtCore import Qt, QDate
from PySide6.QtGui import QFont
from PySide6.QtGui import QColor
from views.settings_view import ProduitTab
from PySide6.QtWidgets import (

    QComboBox, QDateEdit, QDoubleSpinBox, QFormLayout, QHBoxLayout,
    QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton,
    QSpinBox, QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

PRODUITS = [
    "Manuelle scolaire", "Cahier", "Stylo", "Crayon", "Gomme",
    "Trousse", "Cartable", "Tenue Scolaire", "Chocolat", "Biscuit",
    "Jus de paille", "Chips", "Galette",
]


class BibliothequeView(QWidget):
    back_requested = __import__("PySide6.QtCore", fromlist=["Signal"]).Signal()

    def __init__(self, api_client, user_info=None, parent=None):
        self.stock_en_modification = None
        super().__init__(parent)
        self.api_client = api_client
        self.user_info = user_info or {}
        self.stock_data = []
        self.vente_selection = None
        self.stock_selection = None
        self._alerte_visible = True
        self._timer_alerte = __import__(
        "PySide6.QtCore", fromlist=["QTimer"]
        ).QTimer(self)
        self._timer_alerte.timeout.connect(self._basculer_alerte)
        self._timer_alerte.start(5000)
        self.init_ui()
        self.produit_tab.charger_produits()
        self._remplir_combo_vente()
        self.charger_ventes()

    # ---------------- UI ----------------
    def init_ui(self):
        layout = QVBoxLayout(self)

        btn_retour = QPushButton("← Retour au tableau de bord")
        btn_retour.clicked.connect(self.back_requested.emit)
        layout.addWidget(btn_retour)

        self.onglets = QTabWidget()
        layout.addWidget(self.onglets)

        from PySide6.QtWidgets import QDateEdit
        filtre_widget = QWidget()
        filtre_layout = QHBoxLayout(filtre_widget)
        filtre_layout.setContentsMargins(0, 0, 0, 0)
        label_filtre = QLabel("Date :")
        self.filtre_date_vente = QDateEdit()
        self.filtre_date_vente.setCalendarPopup(True)
        self.filtre_date_vente.setDisplayFormat("dd/MM/yyyy")
        self.filtre_date_vente.setDate(date.today())
        self.filtre_date_vente.dateChanged.connect(
            self._filtrer_ventes_par_date
        )
        btn_actualiser = QPushButton("Actualiser")
        btn_actualiser.clicked.connect(
            self._actualiser_ventes
        )
        filtre_layout.addWidget(btn_actualiser)
        filtre_layout.addWidget(label_filtre)
        filtre_layout.addWidget(self.filtre_date_vente)
        self.onglets.setCornerWidget(
            filtre_widget, Qt.TopRightCorner
        )

        self.produit_tab = ProduitTab(
            api_client=self.api_client
        )
        self.onglets.addTab(self.produit_tab, "Approvisionnement")
        self.onglets.addTab(self._onglet_vente(), "Vente")
        self.onglets.addTab(
            self._onglet_etat_vente(), "Etat de Vente"
        )
        # Vente accessible seulement apres selection d'un produit
        self.onglets.setTabEnabled(1, False)
        self.produit_tab.table.selectionModel().currentRowChanged.connect(
            self._on_produit_selectionne
        )

    def _onglet_appro(self):
        w = QWidget()
        layout = QVBoxLayout(w)

        titre = QLabel("Gestion de Stock")
        f = QFont("Times New Roman", 36)
        f.setBold(True)
        titre.setFont(f)
        titre.setAlignment(Qt.AlignCenter)
        layout.addWidget(titre)

        form = QFormLayout()
        self.combo_produit = QComboBox()
        self.combo_produit.setEditable(True)
        self.combo_produit.addItems(PRODUITS)
        self.spin_quantite = QSpinBox()
        self.spin_quantite.setRange(0, 1000000)
        self.spin_quantite.setSpecialValueText(" ")
        self.combo_annee = QComboBox()
        self.combo_annee.addItem("")
        self.edit_date = QDateEdit(QDate.currentDate())
        self.edit_date.setMinimumDate(QDate(2000, 1, 1))
        self.edit_date.setSpecialValueText(" ")
        self.edit_date.setMinimumDate(QDate(2000, 1, 1))
        self.edit_date.setSpecialValueText(" ")
        self.edit_date.setCalendarPopup(True)
        form.addRow("Produits :", self.combo_produit)

        self.input_prix_achat = QLineEdit()
        self.input_prix_achat.setPlaceholderText(
            "Exemple : 5000 (KMF)"
        )
        form.addRow("Prix d'achat (KMF) :", self.input_prix_achat)

        form.addRow("Quantité :", self.spin_quantite)

        self.input_montant_total = QLineEdit()
        self.input_montant_total.setPlaceholderText(
            "Calcul automatique : Prix d'achat x Quantité"
        )
        self.input_montant_total.setReadOnly(True)
        form.addRow("Montant Total (KMF) :", self.input_montant_total)

        form.addRow("Année Scolaire :", self.combo_annee)
        form.addRow("Date d'enregistrement :", self.edit_date)
        self.input_prix_achat.textChanged.connect(
            self._calculer_montant_boutique
        )
        self.spin_quantite.valueChanged.connect(
            self._calculer_montant_boutique
        )

        layout.addLayout(form)

        btn_ajout = QPushButton("Enregistrer l'article")
        btn_ajout.clicked.connect(self.ajouter_stock)
        layout.addWidget(btn_ajout)

        recherche_layout = QHBoxLayout()
        self.recherche_stock = QLineEdit()
        self.recherche_stock.setPlaceholderText("Rechercher un article...")
        self.recherche_stock.textChanged.connect(self.filtrer_stock)
        recherche_layout.addWidget(self.recherche_stock)
        layout.addLayout(recherche_layout)

        self.table_stock = QTableWidget()
        self.table_stock.setColumnCount(7)
        self.table_stock.setHorizontalHeaderLabels(
            [
                "ID",
                "Produits",
                "Prix d'achat (KMF)",
                "Quantité",
                "Montant Total (KMF)",
                "Année scolaire",
                "Date enregistrement",
            ]
        )
        self.table_stock.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_stock.setSelectionBehavior(
            self.table_stock.SelectionBehavior.SelectRows
        )
        layout.addWidget(self.table_stock)

        boutons = QHBoxLayout()
        btn_all = QPushButton("Sélectionner tout")
        btn_all.clicked.connect(self.table_stock.selectAll)
        btn_annuler = QPushButton("Annuler")
        btn_annuler.clicked.connect(self.annuler_selection_stock)
        btn_modif = QPushButton("Modifier")
        btn_modif.clicked.connect(self.modifier_stock)
        btn_suppr = QPushButton("Supprimer")
        btn_suppr.clicked.connect(self.supprimer_stock)
        for b in (btn_all, btn_annuler, btn_modif, btn_suppr):
            boutons.addWidget(b)
        layout.addLayout(boutons)

        return w

    def _calculer_montant_boutique(self):
        def chiffres(txt):
            return "".join(ch for ch in txt if ch.isdigit())

        prix_txt = chiffres(self.input_prix_achat.text())
        prix = float(prix_txt) if prix_txt else 0
        total = prix * self.spin_quantite.value()
        self.input_montant_total.setText(
            f"{int(total)}" if total else ""
        )

    def _onglet_vente(self):
        w = QWidget()
        layout = QVBoxLayout(w)

        form = QFormLayout()
        self.combo_vente_produit = QComboBox()
        self.spin_vendus = QSpinBox()
        self.spin_vendus.setRange(0, 1000000)
        self.spin_montant = QDoubleSpinBox()
        self.spin_montant.setRange(0, 1000000000)
        self.spin_montant.setSuffix(" KMF")
        self.label_date = QLabel(date.today().strftime("%d/%m/%Y"))
        self.label_user = QLabel(
            str(self.user_info.get("username", self.user_info.get("nom", "")))
        )
        form.addRow("Nom du Produit :", self.combo_vente_produit)

        self.input_prix_vente = QLineEdit()
        self.input_prix_vente.setPlaceholderText(
            "Exemple : 6000 (KMF)"
        )
        form.addRow("Prix de Vente (KMF) :", self.input_prix_vente)
        self.input_prix_vente.textChanged.connect(
            self._mettre_a_jour_montant_vente
        )
        self.spin_vendus.valueChanged.connect(
            self._mettre_a_jour_montant_vente
        )
        form.addRow("Quantités Vendues :", self.spin_vendus)
        form.addRow("Montant :", self.spin_montant)
        form.addRow("Date de l'opération :", self.label_date)
        form.addRow("Utilisateur :", self.label_user)
        layout.addLayout(form)

        btn_vente = QPushButton("Enregistrer la vente")
        btn_vente.clicked.connect(self.ajouter_vente)
        layout.addWidget(btn_vente)

        self.table_vente = QTableWidget()
        self.table_vente.setColumnCount(7)
        self.table_vente.setHorizontalHeaderLabels([
            "ID", "Produit", "Quantités Vendues", "Montant (KMF)",
            "Date vendue", "Utilisateur", "Stocks restants",
        ])
        self.table_vente.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        layout.addWidget(self.table_vente)

        boutons = QHBoxLayout()
        btn_modif = QPushButton("Modifier")
        btn_modif.clicked.connect(self.modifier_vente)
        btn_suppr = QPushButton("Supprimer")
        btn_suppr.clicked.connect(self.annuler_vente)
        btn_annuler = QPushButton("Annuler")
        btn_annuler.clicked.connect(self.annuler_vente)
        btn_modif.setFixedWidth(110)
        btn_suppr.setFixedWidth(110)
        btn_annuler.setFixedWidth(110)
        boutons.addWidget(btn_modif)
        boutons.addWidget(btn_suppr)
        boutons.addWidget(btn_annuler)
        btn_cloture = QPushButton("Clôturer la Recette")
        btn_cloture.setFixedWidth(160)
        btn_cloture.clicked.connect(self._cloturer_recette)
        boutons.addWidget(btn_cloture)
        btn_excel = QPushButton("Exporter en Excel")
        btn_excel.clicked.connect(self._exporter_ventes_excel)
        boutons.addWidget(btn_excel)
        btn_pdf = QPushButton("Exporter en PDF")
        btn_pdf.clicked.connect(self._exporter_ventes_pdf)
        boutons.addWidget(btn_pdf)
        layout.addLayout(boutons)

        return w

    def _cloturer_recette(self):
        ventes = getattr(self, "ventes_data", []) or []
        recette = sum(
            float(v.get("montant") or 0)
            * int(v.get("quantite_vendue") or 0)
            for v in ventes
        )
        if recette <= 0:
            QMessageBox.information(
                self,
                "Clôturer la Recette",
                "Aucune recette ? cl?turer.",
            )
            return
        try:
            self.api_client.request(
                "POST",
                "/api/boutique/recettes",
                json={
                    "montant": recette,
                    "utilisateur": self.label_user.text(),
                },
                authenticated=True,
            )
        except Exception as e:
            QMessageBox.warning(
                self, "Clôturer la Recette", str(e)
            )
            return
        QMessageBox.information(
            self,
            "Clôturer la Recette",
            "Recette de "
            + f"{int(recette):,} KMF".replace(",", " ")
            + " enregistr?e.",
        )
        self._rafraichir_etat_vente()

    def _exporter_ventes_excel(self):
        from openpyxl import Workbook
        from PySide6.QtWidgets import QFileDialog

        chemin, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter en Excel",
            "ventes.xlsx",
            "Fichier Excel (*.xlsx)",
        )
        if not chemin:
            return
        wb = Workbook()
        ws = wb.active
        ws.title = "Ventes"
        colonnes = [
            self.table_vente.horizontalHeaderItem(i).text()
            for i in range(self.table_vente.columnCount())
        ]
        ws.append(colonnes)
        for row in range(self.table_vente.rowCount()):
            if self.table_vente.isRowHidden(row):
                continue
            valeurs = []
            for col in range(self.table_vente.columnCount()):
                item = self.table_vente.item(row, col)
                valeurs.append(item.text() if item else "")
            ws.append(valeurs)
        wb.save(chemin)
        QMessageBox.information(
            self, "Export Excel", "Export Excel effectue."
        )

    def _exporter_ventes_pdf(self):
        from PySide6.QtPrintSupport import QPrinter
        from PySide6.QtGui import QTextDocument
        from PySide6.QtWidgets import QFileDialog

        chemin, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter en PDF",
            "ventes.pdf",
            "Fichier PDF (*.pdf)",
        )
        if not chemin:
            return
        html = (
            "<h2>Liste des Ventes</h2>"
            "<table border='1' cellpadding='4'>"
        )
        html += "<tr>"
        for col in range(self.table_vente.columnCount()):
            item = self.table_vente.horizontalHeaderItem(col)
            html += "<th>"
            html += item.text() if item else ""
            html += "</th>"
        html += "</tr>"
        for row in range(self.table_vente.rowCount()):
            if self.table_vente.isRowHidden(row):
                continue
            html += "<tr>"
            for col in range(self.table_vente.columnCount()):
                item = self.table_vente.item(row, col)
                html += "<td>"
                html += item.text() if item else ""
                html += "</td>"
            html += "</tr>"
        html += "</table>"
        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(chemin)
        document = QTextDocument()
        document.setHtml(html)
        document.print_(printer)
        QMessageBox.information(
            self, "Export PDF", "Export PDF effectue."
        )

    def _actualiser_ventes(self):
        self._filtre_actif = False
        for row in range(self.table_vente.rowCount()):
            self.table_vente.setRowHidden(row, False)
        ventes = getattr(self, "ventes_data", []) or []
        recette_totale = sum(
            float(v.get("montant") or 0)
            * int(v.get("quantite_vendue") or 0)
            for v in ventes
        )
        quantites_totales = sum(
            int(v.get("quantite_vendue") or 0)
            for v in ventes
        )
        row_recette = self.table_vente.rowCount() - 1
        cell_qte = self.table_vente.item(row_recette, 2)
        if cell_qte:
            cell_qte.setText(str(quantites_totales))
        cell_montant = self.table_vente.item(row_recette, 3)
        if cell_montant:
            cell_montant.setText(f"{recette_totale:g} KMF")
        self._rafraichir_etat_vente()

    def _filtrer_ventes_par_date(self):
        self._filtre_actif = True
        date_sel = (
            self.filtre_date_vente.date()
            .toString("yyyy-MM-dd")
        )
        derniere = self.table_vente.rowCount() - 1
        for row in range(self.table_vente.rowCount()):
            if row == derniere:
                self.table_vente.setRowHidden(row, False)
                continue
            item = self.table_vente.item(row, 4)
            texte = item.text() if item else ""
            correspond = texte.startswith(date_sel)
            self.table_vente.setRowHidden(row, not correspond)
        ventes_filtrees = [
            v for v in getattr(self, "ventes_data", []) or []
            if str(v.get("date_vendue") or "")
            .startswith(date_sel)
        ]
        recette_filtree = sum(
            float(v.get("montant") or 0)
            * int(v.get("quantite_vendue") or 0)
            for v in ventes_filtrees
        )
        quantites_filtrees = sum(
            int(v.get("quantite_vendue") or 0)
            for v in ventes_filtrees
        )
        row_recette = self.table_vente.rowCount() - 1
        cell_qte = self.table_vente.item(row_recette, 2)
        if cell_qte:
            cell_qte.setText(str(quantites_filtrees))
        cell_montant = self.table_vente.item(row_recette, 3)
        if cell_montant:
            cell_montant.setText(
                f"{recette_filtree:g} KMF"
            )
        self._rafraichir_etat_vente()

    # ---------------- Donnees ----------------
    def _basculer_alerte(self):
        """Fait clignoter l'alerte rouge toutes les 5 secondes."""
        self._alerte_visible = not self._alerte_visible
        self._appliquer_alerte_stock()

    def _appliquer_alerte_stock(self):
        """Colonne 'Stocks restants' : rouge clignotant si < 6."""
        if not hasattr(self, "table_vente"):
            return
        for row in range(self.table_vente.rowCount()):
            item = self.table_vente.item(row, 6)
            if item is None:
                continue
            try:
                restant = int(item.text())
            except (TypeError, ValueError):
                continue
            if restant < 6 and self._alerte_visible:
                item.setBackground(Qt.red)
                item.setForeground(Qt.white)
                f = item.font()
                f.setBold(True)
                item.setFont(f)
            else:
                item.setBackground(Qt.white)
                item.setForeground(Qt.black)
            item.setTextAlignment(Qt.AlignCenter)

    def charger_annees(self):
        self.combo_annee.clear()
        try:
            annees = self.api_client.request(
                "GET", "/api/school-years/all", authenticated=True
            )
            if isinstance(annees, dict):
                annees = annees.get("data", annees.get("items", []))
            for a in annees:
                self.combo_annee.addItem(
                    a.get("libelle", str(a)), a.get("id")
                )
        except Exception as e:
            QMessageBox.warning(self, "Années scolaires", str(e))

    def charger_stock(self):
        try:
            annee_id = self.combo_annee.currentData()
            url = "/api/boutique/stock"
            if annee_id:
                url += f"?school_year_id={annee_id}"
            self.stock_data = self.api_client.request(
                "GET", url, authenticated=True
            )
        except Exception as e:
            QMessageBox.warning(self, "Stock", str(e))
            self.stock_data = []
        self._remplir_table_stock(self.stock_data)
        self._remplir_combo_vente()

    def _remplir_table_stock(self, donnees):
        self.table_stock.setRowCount(0)
        for s in donnees:
            row = self.table_stock.rowCount()
            self.table_stock.insertRow(row)
            def fmt_kmf(v):
                return (
                    f"{int(v):,} KMF".replace(",", " ")
                    if v else ""
                )

            valeurs = [
                s.get("id"),
                s.get("produit"),
                fmt_kmf(s.get("prix_achat")),
                s.get("quantite"),
                fmt_kmf(s.get("montant_total")),
                self._libelle_annee(s.get("school_year_id")),
                s.get("date_enregistrement", ""),
            ]
            for col, v in enumerate(valeurs):
                item = QTableWidgetItem(str(v if v is not None else ""))
                item.setTextAlignment(Qt.AlignCenter)
                self.table_stock.setItem(row, col, item)

        # --- Ligne Total Achat ---
        total_achat = sum(
            float(s.get("montant_total") or 0) for s in donnees
        )
        row_total = self.table_stock.rowCount()
        self.table_stock.insertRow(row_total)

        # Etiquette fusionnee sur les colonnes 0 a 3
        lbl = QTableWidgetItem("Total Achat")
        lbl.setFont(QFont("Times New Roman", 12, QFont.Bold))
        lbl.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.table_stock.setItem(row_total, 0, lbl)
        self.table_stock.setSpan(row_total, 0, 1, 4)

        # Montant total en rouge gras (colonne 4)
        mnt = QTableWidgetItem(
            f"{int(total_achat):,} KMF".replace(",", " ")
        )
        mnt.setForeground(QColor("red"))
        mnt.setFont(QFont("Times New Roman", 12, QFont.Bold))
        mnt.setTextAlignment(Qt.AlignCenter)
        self.table_stock.setItem(row_total, 4, mnt)

        # Colonnes 5-6 fusionnees et vides
        self.table_stock.setSpan(row_total, 5, 1, 2)

    def _libelle_annee(self, annee_id):
        idx = self.combo_annee.findData(annee_id)
        return self.combo_annee.itemText(idx) if idx >= 0 else ""


    def _on_produit_selectionne(self):
        pid = self.produit_tab._produit_selectionne()
        if pid:
            self.onglets.setTabEnabled(1, True)
            self._remplir_combo_vente()
            idx = self.combo_vente_produit.findData(pid)
            if idx >= 0:
                self.combo_vente_produit.setCurrentIndex(idx)

            # Pre-remplir Prix de Vente avec la valeur du produit
            for pr in getattr(self.produit_tab, "produits_data", []):
                if pr.get("id") == pid:
                    self.input_prix_vente.setText(
                        str(pr.get("prix_vente") or "")
                    )
                    self._mettre_a_jour_montant_vente()
                    break

            # Le formulaire Vente affiche uniquement ce produit
            self.combo_vente_produit.setEnabled(False)
        else:
            self.onglets.setTabEnabled(1, False)
            self.combo_vente_produit.setEnabled(True)

    def _remplir_combo_vente(self):
        self.combo_vente_produit.clear()
        for pr in getattr(self.produit_tab, "produits_data", []):
            self.combo_vente_produit.addItem(
                f"{pr.get('nom')} (stock: {pr.get('quantite')})",
                pr.get("id"),
            )

    def filtrer_stock(self, texte):
        texte = texte.lower()
        donnees = [
            s for s in self.stock_data
            if texte in str(s.get("produit", "")).lower()
        ]
        self._remplir_table_stock(donnees)

    def annuler_selection_stock(self):
        self.table_stock.clearSelection()
        self.stock_selection = None

    def _stock_selectionne(self):
        lignes = self.table_stock.selectionModel().selectedRows()
        if not lignes:
            return None
        item = self.table_stock.item(lignes[0].row(), 0)
        return int(item.text()) if item else None

    def ajouter_stock(self):
        produit = self.combo_produit.currentText().strip()
        if not produit:
            QMessageBox.warning(self, "Stock", "Saisissez un produit.")
            return

        prix_txt = self.input_prix_achat.text().strip()
        prix = float(prix_txt) if prix_txt else 0
        montant = self.spin_quantite.value() * prix

        donnees = {
            "produit": produit,
            "prix_achat": prix,
            "quantite": self.spin_quantite.value(),
            "montant_total": montant,
            "school_year_id": self.combo_annee.currentData(),
        }

        try:
            if self.stock_en_modification:
                # Mode edition : modifier la ligne existante
                self.api_client.request(
                    "PUT",
                    f"/api/boutique/stock/{self.stock_en_modification}",
                    json=donnees,
                    authenticated=True,
                )
            else:
                # Nouvel article
                self.api_client.request(
                    "POST",
                    "/api/boutique/stock",
                    json=donnees,
                    authenticated=True,
                )
        except Exception as e:
            QMessageBox.warning(self, "Stock", str(e))
            return

        self._reinitialiser_formulaire_stock()
        self.charger_stock()

    def _reinitialiser_formulaire_stock(self):
        self.stock_en_modification = None
        self.combo_produit.setEditText("")
        self.input_prix_achat.clear()
        self.spin_quantite.setValue(0)
        self.input_montant_total.clear()

    def modifier_stock(self):
        sid = self._stock_selectionne()
        if sid is None:
            QMessageBox.information(
                self, "Stock", "Sélectionnez un article."
            )
            return

        self.stock_en_modification = sid
        ligne = self.table_stock.currentRow()

        # Produit (colonne 1)
        self.combo_produit.setCurrentText(
            self.table_stock.item(ligne, 1).text()
        )

        # Prix d'achat (colonne 2) : retirer "KMF" et les espaces
        prix_txt = self.table_stock.item(ligne, 2).text()
        prix_txt = prix_txt.replace("KMF", "").replace(" ", "").strip()
        self.input_prix_achat.setText(prix_txt)

        # Quantite (colonne 3)
        quantite_txt = self.table_stock.item(ligne, 3).text()
        self.spin_quantite.setValue(int(quantite_txt or 0))

        # Recalculer le Montant Total
        self._calculer_montant_boutique()

        try:
            self.api_client.request(
                "PUT",
                f"/api/boutique/stock/{sid}",
                json={
                    "produit": self.combo_produit.currentText(),
                    "prix_achat": float(prix_txt) if prix_txt else 0,
                    "quantite": self.spin_quantite.value(),
                    "montant_total": (
                        float(self.input_montant_total.text())
                        if self.input_montant_total.text()
                        else 0
                    ),
                    "school_year_id": self.combo_annee.currentData(),
                },
                authenticated=True,
            )
        except Exception as e:
            QMessageBox.warning(self, "Stock", str(e))
            return
        self.charger_stock()

    def supprimer_stock(self):
        sid = self._stock_selectionne()
        if sid is None:
            QMessageBox.information(self, "Stock", "Sélectionnez un article.")
            return
        try:
            self.api_client.request(
                "DELETE", f"/api/boutique/stock/{sid}", authenticated=True
            )
        except Exception as e:
            QMessageBox.warning(self, "Stock", str(e))
            return
        self.charger_stock()

    def charger_ventes(self):
        try:
            ventes = self.api_client.request(
                "GET", "/api/boutique/ventes", authenticated=True
            )
        except Exception as e:
            QMessageBox.warning(self, "Ventes", str(e))
            ventes = []
        self.ventes_data = ventes
        self.table_vente.setRowCount(0)
        for v in ventes:
            row = self.table_vente.rowCount()
            self.table_vente.insertRow(row)
            valeurs = [
                v.get("id"), v.get("produit"), v.get("quantite_vendue"),
                v.get("montant"), v.get("date_vendue"),
                v.get("utilisateur"), v.get("stocks_restants"),
            ]
            for col, val in enumerate(valeurs):
                item = QTableWidgetItem(str(val if val is not None else ""))
                item.setTextAlignment(Qt.AlignCenter)
                self.table_vente.setItem(row, col, item)
            self._appliquer_alerte_stock()

        self._rafraichir_etat_vente()

        # Ligne TOTAL : somme des quantites vendues et des montants
        total_quantites = sum(
            v.get("quantite_vendue") or 0 for v in ventes
        )
        total_montant = sum(
            float(v.get("montant") or 0)
            * int(v.get("quantite_vendue") or 0)
            for v in ventes
        )

        row = self.table_vente.rowCount()
        self.table_vente.insertRow(row)

        label = QTableWidgetItem("RECETTE")
        label.setBackground(Qt.red)
        label.setForeground(Qt.white)
        f = label.font()
        f.setBold(True)
        label.setFont(f)
        label.setTextAlignment(Qt.AlignCenter)
        self.table_vente.setItem(row, 0, label)
        self.table_vente.setSpan(row, 0, 1, 2)

        cell_qte = QTableWidgetItem(str(total_quantites))
        cell_qte.setForeground(Qt.red)
        fq = cell_qte.font()
        fq.setBold(True)
        cell_qte.setFont(fq)
        cell_qte.setTextAlignment(Qt.AlignCenter)
        self.table_vente.setItem(row, 2, cell_qte)

        cell_montant = QTableWidgetItem(f"{total_montant:g} KMF")
        cell_montant.setForeground(Qt.red)
        fm = cell_montant.font()
        fm.setBold(True)
        cell_montant.setFont(fm)
        cell_montant.setTextAlignment(Qt.AlignCenter)
        self.table_vente.setItem(row, 3, cell_montant)

    def _mettre_a_jour_montant_vente(self):
        try:
            prix_vente = float(
                self.input_prix_vente.text().replace(" ", "") or 0
            )
        except ValueError:
            prix_vente = 0
        self.spin_montant.setValue(
            prix_vente * self.spin_vendus.value()
        )


    def _rafraichir_apres_operation_vente(self):
        from PySide6.QtCore import QSignalBlocker

        onglet_actif = self.onglets.currentWidget()
        produit_id = self.combo_vente_produit.currentData()
        table = self.produit_tab.table

        # Ignorer les changements de selection dus au rechargement.
        bloqueur_table = QSignalBlocker(table)
        bloqueur_selection = QSignalBlocker(table.selectionModel())
        try:
            self.charger_ventes()
            self.produit_tab.charger_produits()

            # Retrouver le produit par son ID, pas par sa position.
            for ligne in range(table.rowCount()):
                item = table.item(ligne, 0)
                if item and item.text() == str(produit_id):
                    table.setCurrentCell(ligne, 0)
                    table.selectRow(ligne)
                    break

            self._remplir_combo_vente()
            index = self.combo_vente_produit.findData(produit_id)
            if index >= 0:
                self.combo_vente_produit.setCurrentIndex(index)
            self.combo_vente_produit.setEnabled(False)

            # Conserver Vente ouvert si l'utilisateur s'y trouvait.
            index_onglet = self.onglets.indexOf(onglet_actif)
            if index_onglet >= 0:
                self.onglets.setTabEnabled(index_onglet, True)
                self.onglets.setCurrentWidget(onglet_actif)
        finally:
            bloqueur_selection.unblock()
            bloqueur_table.unblock()

    def ajouter_vente(self):
        stock_id = self.combo_vente_produit.currentData()
        if stock_id is None:
            QMessageBox.warning(self, "Vente", "Aucun article en stock.")
            return
        try:
            self.api_client.request(
                "POST",
                "/api/boutique/ventes",
                json={
                    "produit_id": self.combo_vente_produit.currentData(),
                    "produit": self.combo_vente_produit.currentText(),
                    "quantite_vendue": self.spin_vendus.value(),
                    "montant": self.spin_montant.value(),
                    "utilisateur": self.label_user.text(),
                },
                authenticated=True,
            )
        except Exception as e:
            QMessageBox.warning(self, "Vente", str(e))
            return
        self._rafraichir_apres_operation_vente()


    def _onglet_etat_vente(self):
        from PySide6.QtWidgets import (
            QWidget, QVBoxLayout, QLabel, QTableWidget,
            QTableWidgetItem, QHeaderView,
        )

        page = QWidget()
        layout = QVBoxLayout(page)

        titre = QLabel("Etat de Vente")
        police = QFont("Times New Roman", 30)
        police.setBold(True)
        titre.setFont(police)
        titre.setAlignment(Qt.AlignCenter)
        layout.addWidget(titre)

        self.table_etat_vente = QTableWidget()
        self.table_etat_vente.setColumnCount(5)
        self.table_etat_vente.setHorizontalHeaderLabels(
            [
                "Recette enrégistrée (KMF)",
                "Date d'Opération",
                "Total Achat (KMF)",
                "Total Vente (KMF)",
                "Bénéfice Prévisionnel (KMF)",
            ]
        )
        self.table_etat_vente.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_etat_vente.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        layout.addWidget(self.table_etat_vente)

        return page

    def _rafraichir_etat_vente(self):
        if not hasattr(self, "table_etat_vente"):
            return

        produits = getattr(self.produit_tab, "produits_data", []) or []
        ventes = getattr(self, "ventes_data", []) or []
        try:
            self.recettes_data = self.api_client.request(
                "GET",
                "/api/boutique/recettes",
                authenticated=True,
            )
        except Exception:
            self.recettes_data = []

        def _quantite_initiale(pr):
            vendues = sum(
                int(v.get("quantite_vendue") or 0)
                for v in ventes
                if v.get("produit") == pr.get("nom")
            )
            return int(pr.get("quantite") or 0) + vendues

        total_achat = sum(
            float(pr.get("prix_achat") or 0)
            * _quantite_initiale(pr)
            for pr in produits
        )

        # Total Vente = Total Prix de vente de Gestion des Produits
        total_vente = sum(
            float(pr.get("prix_vente") or 0)
            * _quantite_initiale(pr)
            for pr in produits
        )

        # Recette enregistree = RECETTE de la table Vente
        date_sel = (
            self.filtre_date_vente.date()
            .toString("yyyy-MM-dd")
            if hasattr(self, "filtre_date_vente")
            else None
        )
        if date_sel and getattr(
            self, "_filtre_actif", False
        ):
            ventes_filtrees = [
                v for v in ventes
                if str(v.get("date_vendue") or "")
                .startswith(date_sel)
            ]
        else:
            ventes_filtrees = ventes
        recette_enregistree = sum(
            float(v.get("montant") or 0)
            * int(v.get("quantite_vendue") or 0)
            for v in ventes_filtrees
        )

        # Total Prix de vente = somme(Prix de vente x Quantite)
        total_prix_vente = total_vente

        # Total Prix d'achat = somme(Prix d'achat x Quantite)
        total_prix_achat = sum(
            float(pr.get("prix_achat") or 0)
            * _quantite_initiale(pr)
            for pr in produits
        )

        # Benefice previsionnel = Total Prix de vente - Total Prix d'achat
        benefice_previsionnel = total_vente - total_achat

        recettes = getattr(self, "recettes_data", []) or []
        self.table_etat_vente.setRowCount(0)

        for r in recettes:
            row = self.table_etat_vente.rowCount()
            self.table_etat_vente.insertRow(row)
            valeurs = [
                f"{int(r.get('montant') or 0):,} KMF".replace(",", " "),
                str(r.get("date_operation") or "")[:10],
                "",
                "",
                "",
            ]
            for colonne, valeur in enumerate(valeurs):
                item = QTableWidgetItem(str(valeur))
                item.setTextAlignment(Qt.AlignCenter)
                self.table_etat_vente.setItem(row, colonne, item)

        if recettes:
            total_recettes = sum(
                float(r.get("montant") or 0) for r in recettes
            )
        else:
            total_recettes = recette_enregistree

        row_total = self.table_etat_vente.rowCount()
        self.table_etat_vente.insertRow(row_total)
        valeurs = [
            total_recettes,
            "",
            total_achat,
            total_vente,
            benefice_previsionnel,
        ]
        for colonne, valeur in enumerate(valeurs):
            if colonne == 1:
                item = QTableWidgetItem("")
            else:
                item = QTableWidgetItem(
                    f"{int(valeur):,} KMF".replace(",", " ")
                )
            item.setTextAlignment(Qt.AlignCenter)
            if colonne >= 2:
                item.setForeground(
                    QColor("green") if valeur >= 0 else QColor("red")
                )
                police = item.font()
                police.setBold(True)
                item.setFont(police)
            self.table_etat_vente.setItem(row_total, colonne, item)

    def _vente_selectionnee(self):
        lignes = self.table_vente.selectionModel().selectedRows()
        if not lignes:
            return None
        item = self.table_vente.item(lignes[0].row(), 0)
        return int(item.text()) if item else None

    def modifier_vente(self):
        vid = self._vente_selectionnee()
        if vid is None:
            QMessageBox.information(self, "Vente", "Sélectionnez une vente.")
            return
        try:
            self.api_client.request(
                "PUT",
                f"/api/boutique/ventes/{vid}",
                json={
                    "quantite_vendue": self.spin_vendus.value(),
                    "montant": self.spin_montant.value(),
                },
                authenticated=True,
            )
        except Exception as e:
            QMessageBox.warning(self, "Vente", str(e))
            return
        self._rafraichir_apres_operation_vente()

    def annuler_vente(self):
        vid = self._vente_selectionnee()
        if vid is None:
            QMessageBox.information(self, "Vente", "Sélectionnez une vente.")
            return
        try:
            self.api_client.request(
                "DELETE", f"/api/boutique/ventes/{vid}", authenticated=True
            )
        except Exception as e:
            QMessageBox.warning(self, "Vente", str(e))
            return
        self._rafraichir_apres_operation_vente()



