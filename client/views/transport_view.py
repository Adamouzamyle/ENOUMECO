# -*- coding: utf-8 -*-
from datetime import date

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont
from PySide6.QtGui import (
    QPageSize,
    QTextDocument,
)
from PySide6.QtPrintSupport import (
    QPrinter,
    QPrintPreviewDialog,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

MOIS_SCOLAIRES = [
    "Septembre", "Octobre", "Novembre", "Décembre",
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
]



def nombre_en_lettres(n):
    unites = ["zero", "un", "deux", "trois", "quatre", "cinq", "six",
              "sept", "huit", "neuf", "dix", "onze", "douze", "treize",
              "quatorze", "quinze", "seize", "dix-sept", "dix-huit",
              "dix-neuf"]
    dizaines = ["", "", "vingt", "trente", "quarante", "cinquante",
                "soixante", "soixante", "quatre-vingt", "quatre-vingt"]

    def centaine(x):
        if x < 20:
            return unites[x]
        if x < 100:
            d, u = divmod(x, 10)
            if d in (7, 8) and u == 0:
                return dizaines[d] + ("s" if d == 8 else "")
            if d in (7, 9):
                base = "soixante" if d == 7 else "quatre-vingt"
                return base + "-" + unites[10 + u]
            if u == 1 and d != 8:
                return dizaines[d] + "-et-un"
            return dizaines[d] + ("-" + unites[u] if u else "")
        c, r = divmod(x, 100)
        s = "cent" if c == 1 else unites[c] + " cent"
        if r == 0 and c > 1:
            s += "s"
        return s + (" " + centaine(r) if r else "")

    if n == 0:
        return "zero"
    parties = []
    for valeur, nom in ((10**9, "milliard"), (10**6, "million"),
                        (10**3, "mille")):
        q, n = divmod(n, valeur)
        if q:
            if nom == "mille":
                parties.append("mille" if q == 1 else centaine(q) + " mille")
            else:
                parties.append(centaine(q) + " " + nom +
                               ("s" if q > 1 else ""))
    if n:
        parties.append(centaine(n))
    return " ".join(parties)



class TransportView(QWidget):
    retour_dashboard = Signal()
    back_requested = Signal()

    def __init__(self, api_client, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.abonnements_data = []
        self.abonnement_courant = None
        self.bus_courant = None
        self.editing_bus = None
        self.editing_abonnement = None
        self.editing_carburant = None
        self.editing_mecanique = None
        self._chargement_paiements = False
        self._paiements_courants = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)

        titre = QLabel("<h2>🚌 Transport</h2>")
        btn_retour_transport = QPushButton("← Retour")
        btn_retour_transport.clicked.connect(self.back_requested.emit)
        layout.addWidget(btn_retour_transport)
        layout.addWidget(titre)

        # Bouton de retour au Dashboard
        barre_haut = QHBoxLayout()
        barre_haut.addStretch()
        self.btn_retour_dashboard = QPushButton("← Retour au Dashboard")
        self.btn_retour_dashboard.clicked.connect(
            self.retour_au_dashboard
        )
        barre_haut.addWidget(self.btn_retour_dashboard)

        barre_filtres = QHBoxLayout()
        barre_filtres.addWidget(QLabel("Date de paiement :"))
        self.filtre_date_paiement = QDateEdit()
        self.filtre_date_paiement.setCalendarPopup(True)
        self.filtre_date_paiement.setDisplayFormat("dd/MM/yyyy")
        self.filtre_date_paiement.setMinimumDate(
            QDate(2000, 1, 1)
        )
        self.filtre_date_paiement.setDate(
            self.filtre_date_paiement.minimumDate()
        )
        self.filtre_date_paiement.setSpecialValueText("Toutes")
        self.filtre_date_paiement.dateChanged.connect(
            self._filtrer_abonnements
        )
        barre_filtres.addWidget(self.filtre_date_paiement)
        barre_filtres.addWidget(QLabel("État de paiement :"))
        self.filtre_etat_paiement = QComboBox()
        self.filtre_etat_paiement.addItem("Tous")
        self.filtre_etat_paiement.currentTextChanged.connect(
            self._filtrer_abonnements
        )
        barre_filtres.addWidget(self.filtre_etat_paiement)
        self.btn_actualiser_abonnements = QPushButton(
            "🔄 Actualiser"
        )
        self.btn_actualiser_abonnements.clicked.connect(
            self._actualiser_abonnements
        )
        barre_filtres.addWidget(
            self.btn_actualiser_abonnements
        )
        barre_filtres.addStretch()
        layout.addLayout(barre_filtres)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.tabs.addTab(self._creer_onglet_abonnement(), "Abonnement")
        self.tabs.addTab(self._creer_onglet_paiement(), "Paiement")
        # Paiement accessible uniquement apres selection d'un eleve
        self.tabs.setTabEnabled(1, False)
        self.tabs.addTab(
            self._creer_onglet_convocation(), "Convocation"
        )
        self.tabs.addTab(self._creer_onglet_bus(), "Gestion des Bus")
        self.tabs.addTab(
            self._creer_onglet_carburant(), "Etat Carburant du Bus"
        )
        self.tabs.addTab(
            self._creer_onglet_mecanique(), "Etat Mécanique"
        )
        self.tabs.addTab(
            self._creer_onglet_situation(), "Situation Financière des Bus"
        )
        # Accessibles uniquement apres selection d'un bus
        self._desactiver_onglets_bus()

        self.load_abonnements()
        self.load_classes_et_annees()

    # ---------------- ONGLET ABONNEMENT ----------------

    def retour_au_dashboard(self):
        self.retour_dashboard.emit()
        # Si la vue est une fenetre independante, la fermer
        try:
            self.close()
        except Exception:
            pass

    def _creer_onglet_abonnement(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        form = QFormLayout()
        self.input_matricule = QLineEdit()
        self.input_matricule.setPlaceholderText(
            "Matricule de l'élève"
        )
        self.input_matricule.returnPressed.connect(
            self._rechercher_eleve_abonnement
        )
        form.addRow("Matricule :", self.input_matricule)

        self.input_eleve = QLineEdit()
        self.input_eleve.setPlaceholderText(
            "Nom et prnom de l'élève"
        )
        form.addRow("Nom et Prnom de l'élève :", self.input_eleve)

        self.combo_classe = QComboBox()
        self.combo_classe.setVisible(False)

        self.input_classe = QLineEdit()
        self.input_classe.setReadOnly(True)
        self.input_classe.setPlaceholderText(
            "Classe de l'élève"
        )
        form.addRow("Classe de l'élève :", self.input_classe)

        self.combo_annee = QComboBox()
        self.combo_annee.setVisible(False)

        self.input_annee = QLineEdit()
        self.input_annee.setReadOnly(True)
        self.input_annee.setPlaceholderText(
            "Année scolaire"
        )
        form.addRow("Année scolaire :", self.input_annee)

        self.input_lieu = QLineEdit()
        self.input_lieu.setPlaceholderText("Lieu de résidence")
        form.addRow("Lieu de résidence :", self.input_lieu)

        self.input_parent = QLineEdit()
        self.input_parent.setReadOnly(True)
        self.input_parent.setPlaceholderText(
            "Nom du Parent"
        )
        form.addRow("Nom du Parent :", self.input_parent)

        self.input_telephone = QLineEdit()
        self.input_telephone.setPlaceholderText(
            "Numros Tél. des parents"
        )
        form.addRow("Numros Tél. des parents :", self.input_telephone)

        self.combo_bus_abonnement = QComboBox()
        self.combo_bus_abonnement.addItem(
            "-- S\u00e9lectionner --", None
        )
        form.addRow(
            "Bus affect\u00e9 :",
            self.combo_bus_abonnement
        )

        self.input_frais = QLineEdit()
        self.input_frais.setPlaceholderText("Exemple : 250000 (KMF)")
        form.addRow("Frais du Transport (KMF) :", self.input_frais)

        layout.addLayout(form)

        boutons = QHBoxLayout()
        self.btn_enregistrer_abonnement = QPushButton("💾 Enregistrer")
        self.btn_enregistrer_abonnement.clicked.connect(
            self.on_enregistrer_abonnement
        )
        boutons.addWidget(self.btn_enregistrer_abonnement)

        btn_annuler = QPushButton("← Retour")
        btn_annuler.clicked.connect(self.back_requested.emit)
        boutons.addWidget(btn_annuler)
        boutons.addStretch()
        layout.addLayout(boutons)

        filtre_bus_ab = QHBoxLayout()
        filtre_bus_ab.addWidget(
            QLabel("Etat de Bus :")
        )
        self.filtre_bus_abonnement = QComboBox()
        self.filtre_bus_abonnement.addItem("Tous")
        self.filtre_bus_abonnement.currentTextChanged.connect(
            lambda _: self._filtrer_abonnements()
        )
        filtre_bus_ab.addWidget(
            self.filtre_bus_abonnement
        )
        btn_pdf_ab = QPushButton("Exporter en PDF")
        btn_pdf_ab.clicked.connect(
            self._exporter_abonnements_pdf
        )
        filtre_bus_ab.addWidget(btn_pdf_ab)
        filtre_bus_ab.addStretch()
        layout.addLayout(filtre_bus_ab)

        self.table_abonnements = QTableWidget()
        self.table_abonnements.setColumnCount(11)
        self.table_abonnements.setHorizontalHeaderLabels(
            [
                "Matricule",
                "Bus affect\u00e9",
                "Nom et Pr\u00e9nom",
                "Lieu de r\u00e9sidence",
                "N\u00b0 T\u00e9l. des parents",
                "Classe",
                "Ann\u00e9e Scolaire",
                "Frais de Transport",
                "Etat de paiement",
                "Date de paiement",
                "Montant Total pay\u00e9",
            ]
        )
        self.table_abonnements.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_abonnements.setSelectionBehavior(
            QTableWidget.SelectRows
        )
        self.table_abonnements.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        self.table_abonnements.itemDoubleClicked.connect(
            self.on_abonnement_double_click
        )
        self.table_abonnements.itemSelectionChanged.connect(
            self.on_abonnement_selection_changed
        )
        boutons_abonnements = QHBoxLayout()
        boutons_abonnements.addStretch()
        btn_mod_abonnements = QPushButton("✏️ Modifier")
        btn_mod_abonnements.clicked.connect(
            lambda _, t=self.table_abonnements, r="abonnements":
            self.on_modifier_generique(t, r)
        )
        btn_sup_abonnements = QPushButton("🗑️ Supprimer")
        btn_sup_abonnements.clicked.connect(
            lambda _, t=self.table_abonnements, r="abonnements":
            self.on_supprimer_generique(t, r)
        )
        boutons_abonnements.addWidget(btn_mod_abonnements)
        boutons_abonnements.addWidget(btn_sup_abonnements)
        layout.addLayout(boutons_abonnements)

        layout.addWidget(self.table_abonnements)

        return widget

    def load_classes_et_annees(self):
        try:
            classes = self.api_client.request(
                "GET", "/api/classes-settings", authenticated=True
            )
            self.combo_classe.clear()
            self.combo_classe.addItem("-- Sélectionner --", None)
            if isinstance(classes, list):
                for cl in classes:
                    self.combo_classe.addItem(
                        str(cl.get("nom", "")), cl.get("id")
                    )

            annees = self.api_client.request(
                "GET", "/api/school-years/all", authenticated=True
            )
            self.combo_annee.clear()
            self.combo_annee.addItem("-- Sélectionner --", None)
            if isinstance(annees, list):
                for an in annees:
                    self.combo_annee.addItem(
                        str(an.get("libelle", "") or an.get("nom", "")),
                        an.get("id"),
                    )
        except Exception as error:
            QMessageBox.warning(
                self, "Chargement", 
                "Impossible de charger classes/années.\n\n" + str(error)
            )

    def load_abonnements(self):
        self.table_abonnements.setRowCount(0)
        self.abonnements_data = []

        try:
            data = self.api_client.request(
                "GET", "/api/transport/abonnements", authenticated=True
            )
            if isinstance(data, list):
                self.abonnements_data = data
                self._remplir_filtre_bus_abonnement()
                for a in data:
                    row = self.table_abonnements.rowCount()
                    self.table_abonnements.insertRow(row)

                    frais = a.get("frais_transport")
                    frais_txt = (
                        f"{int(frais):,} KMF".replace(",", " ")
                        if frais else ""
                    )
                    total = a.get("montant_total_paye")
                    total_txt = (
                        f"{int(total):,} KMF".replace(",", " ")
                        if total else ""
                    )
                    date_txt = str(a.get("date_paiement") or "")[:10]
                    if date_txt:
                        try:
                            an, mois, jour = date_txt.split("-")
                            date_txt = f"{jour}/{mois}/{an}"
                        except Exception:
                            pass

                    valeurs = [
                        a.get("matricule") or "",
                        a.get("bus_affecte") or "",
                        a.get("eleve_nom_prenom", ""),
                        a.get("eleve_lieu") or "",
                        a.get("eleve_telephone") or "",
                        self._nom_classe(a.get("classe_id")),
                        self._nom_annee(a.get("school_year_id")),
                        frais_txt,
                        a.get("etat_paiement", ""),
                        date_txt,
                        total_txt,
                    ]
                    for col, val in enumerate(valeurs):
                        item = QTableWidgetItem(str(val))
                        item.setTextAlignment(
                            Qt.AlignCenter | Qt.AlignVCenter
                        )
                        if col in (7, 10):
                            # Frais de Transport / Montant Total paye
                            item.setForeground(
                                QBrush(QColor("#CC0000"))
                            )
                            police = QFont()
                            police.setBold(True)
                            item.setFont(police)
                        else:
                            item.setForeground(
                                QBrush(QColor("#1A4FA0"))
                            )
                        if col == 0:
                            item.setData(Qt.UserRole, a)
                        if col == 10:
                            item.setData(
                                Qt.UserRole, float(total or 0)
                            )
                        self.table_abonnements.setItem(row, col, item)
                    self.table_abonnements.item(row, 0).setData(
                        Qt.UserRole, a
                    )
            self._ajouter_ligne_total_abonnements()
            self._maj_etats_filtre()
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible de charger les abonnements.\n\n" + str(error)
            )

    def _ajouter_ligne_total_abonnements(self, total=None):
        if total is None:
            total = sum(
                float(a.get("montant_total_paye") or 0)
                for a in getattr(self, "abonnements_data", []) or []
            )
        row = self.table_abonnements.rowCount()
        self.table_abonnements.insertRow(row)
        label = QTableWidgetItem("TOTAL")
        label.setBackground(QBrush(QColor("#CC0000")))
        label.setForeground(QBrush(QColor("#FFFFFF")))
        police = QFont()
        police.setBold(True)
        label.setFont(police)
        label.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        self.table_abonnements.setItem(row, 0, label)
        self.table_abonnements.setSpan(row, 0, 1, 10)
        cell = QTableWidgetItem(
            f"{total:,.0f} KMF".replace(",", " ")
        )
        cell.setBackground(QBrush(QColor("#CC0000")))
        cell.setForeground(QBrush(QColor("#FFFFFF")))
        cell.setFont(police)
        cell.setTextAlignment(Qt.AlignCenter | Qt.AlignVCenter)
        cell.setData(Qt.UserRole, total)
        self.table_abonnements.setItem(row, 10, cell)

    def _maj_etats_filtre(self):
        etats = sorted({
            str(a.get("etat_paiement") or "").strip()
            for a in getattr(self, "abonnements_data", []) or []
            if a.get("etat_paiement")
        })
        self.filtre_etat_paiement.blockSignals(True)
        self.filtre_etat_paiement.clear()
        self.filtre_etat_paiement.addItem("Tous")
        for e in etats:
            self.filtre_etat_paiement.addItem(e)
        self.filtre_etat_paiement.blockSignals(False)

    def _remplir_filtre_bus_abonnement(self):
        combo = getattr(
            self, "filtre_bus_abonnement", None
        )
        if combo is None:
            return
        courant = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("Tous")
        immats = sorted({
            str(a.get("bus_affecte") or "").strip()
            for a in getattr(
                self, "abonnements_data", []
            ) or []
            if a.get("bus_affecte")
        })
        for imm in immats:
            combo.addItem(imm)
        if courant:
            idx = combo.findText(courant)
            if idx >= 0:
                combo.setCurrentIndex(idx)
        combo.blockSignals(False)

    def _exporter_abonnements_pdf(self):
        table = self.table_abonnements
        lignes_visibles = [
            r for r in range(table.rowCount())
            if not table.isRowHidden(r)
        ]
        if not lignes_visibles:
            QMessageBox.information(
                self, "Export PDF",
                "Aucune ligne \u00e0 exporter."
            )
            return
        bus_sel = "Tous"
        if hasattr(self, "filtre_bus_abonnement"):
            bus_sel = (
                self.filtre_bus_abonnement.currentText()
                or "Tous"
            )
        entetes = ""
        for col in range(table.columnCount()):
            entetes += (
                "<th>"
                + table.horizontalHeaderItem(col).text()
                + "</th>"
            )
        lignes_html = ""
        for r in lignes_visibles:
            cellules = ""
            for col in range(table.columnCount()):
                item = table.item(r, col)
                cellules += (
                    "<td>"
                    + (item.text() if item else "")
                    + "</td>"
                )
            lignes_html += f"<tr>{cellules}</tr>"
        html = f"""
        <h2>Abonnements Transport</h2>
        <p>Filtre Etat de Bus : {bus_sel}</p>
        <table border="1" cellspacing="0" cellpadding="4">
        <tr>{entetes}</tr>
        {lignes_html}
        </table>
        """
        try:
            from PySide6.QtPrintSupport import QPrinter
            from PySide6.QtGui import QTextDocument
            from PySide6.QtWidgets import QFileDialog
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            nom = (
                "abonnements_"
                + bus_sel.replace(" ", "_")
                + ".pdf"
            )
            chemin, _ = QFileDialog.getSaveFileName(
                self, "Enregistrer le PDF", nom,
                "Fichiers PDF (*.pdf)"
            )
            if not chemin:
                return
            if not chemin.lower().endswith(".pdf"):
                chemin += ".pdf"
            printer.setOutputFileName(chemin)
            doc = QTextDocument()
            doc.setHtml(html)
            doc.print_(printer)
            QMessageBox.information(
                self, "Export PDF",
                "PDF export\u00e9 avec succ\u00e8s :\n"
                + chemin
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible d'exporter en PDF.\n\n"
                + str(error)
            )

    def _filtrer_abonnements(self):
        date_sel = self.filtre_date_paiement.date()
        filtre_date_actif = (
            date_sel != self.filtre_date_paiement.minimumDate()
        )
        date_txt = date_sel.toString("dd/MM/yyyy")
        etat_sel = self.filtre_etat_paiement.currentText()
        bus_sel = "Tous"
        if hasattr(self, "filtre_bus_abonnement"):
            bus_sel = (
                self.filtre_bus_abonnement.currentText()
                or "Tous"
            )
        total_filtre = 0.0
        for row in range(self.table_abonnements.rowCount()):
            item_label = self.table_abonnements.item(row, 0)
            if item_label and item_label.text() == "TOTAL":
                cell = self.table_abonnements.item(row, 10)
                if cell:
                    cell.setText(
                        f"{total_filtre:,.0f} KMF".replace(",", " ")
                    )
                    cell.setData(Qt.UserRole, total_filtre)
                continue
            item_date = self.table_abonnements.item(row, 9)
            item_etat = self.table_abonnements.item(row, 8)
            item_total = self.table_abonnements.item(row, 10)
            correspond = True
            if filtre_date_actif:
                correspond = (
                    item_date is not None
                    and item_date.text() == date_txt
                )
            if correspond and etat_sel != "Tous":
                correspond = (
                    item_etat is not None
                    and item_etat.text() == etat_sel
                )
            if correspond and bus_sel != "Tous":
                item_bus = (
                    self.table_abonnements.item(row, 1)
                )
                correspond = (
                    item_bus is not None
                    and item_bus.text() == bus_sel
                )
            self.table_abonnements.setRowHidden(row, not correspond)
            if correspond and item_total:
                total_filtre += float(
                    item_total.data(Qt.UserRole) or 0
                )

    def _actualiser_abonnements(self):
        self.filtre_date_paiement.setDate(
            self.filtre_date_paiement.minimumDate()
        )
        self.filtre_etat_paiement.setCurrentText("Tous")
        self._filtrer_abonnements()

    def _nom_classe(self, classe_id):
        if classe_id is None:
            return ""
        index = self.combo_classe.findData(classe_id)
        return (
            self.combo_classe.itemText(index)
            if index >= 0 else ""
        )

    def _nom_annee(self, annee_id):
        if annee_id is None:
            return ""
        index = self.combo_annee.findData(annee_id)
        return (
            self.combo_annee.itemText(index)
            if index >= 0 else ""
        )

    def _rechercher_eleve_abonnement(self):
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
                nom = (
                    str(eleve.get("nom") or "")
                    + " "
                    + str(eleve.get("prenom") or "")
                ).strip()
                if not nom:
                    nom = (
                        str(eleve.get("last_name") or "")
                        + " "
                        + str(eleve.get("first_name") or "")
                    ).strip()
                self.input_eleve.setText(nom)
                classe = (
                    eleve.get("classe")
                    or eleve.get("classe_nom") or ""
                )
                if isinstance(classe, dict):
                    classe = classe.get("nom", "")
                self.input_classe.setText(str(classe))
                idx_classe = self.combo_classe.findData(
                    eleve.get("classe_id")
                )
                if idx_classe >= 0:
                    self.combo_classe.setCurrentIndex(idx_classe)
                annee = (
                    eleve.get("annee_scolaire")
                    or eleve.get("school_year") or ""
                )
                if isinstance(annee, dict):
                    annee = annee.get(
                        "libelle", annee.get("nom", "")
                    )
                self.input_annee.setText(str(annee))
                annee_id = (
                    eleve.get("annee_scolaire_id")
                    or eleve.get("school_year_id")
                )
                idx_annee = self.combo_annee.findData(annee_id)
                if idx_annee >= 0:
                    self.combo_annee.setCurrentIndex(idx_annee)
                lieu = (
                    eleve.get("lieu_residence")
                    or eleve.get("adresse")
                    or eleve.get("lieu") or ""
                )
                self.input_lieu.setText(str(lieu))
                tel_a = (
                    eleve.get("telephone_parent_a")
                    or eleve.get("tel_parent_a") or ""
                )
                tel_b = (
                    eleve.get("telephone_parent_b")
                    or eleve.get("tel_parent_b") or ""
                )
                telephones = " / ".join(
                    t for t in (str(tel_a), str(tel_b)) if t
                )
                self.input_telephone.setText(telephones)
                parent_nom = str(
                    eleve.get("parent_full_name") or ""
                ).strip()
                if not parent_nom:
                    try:
                        detail = self.api_client.request(
                            "GET",
                            f"/api/students/{eleve.get('id')}/",
                            authenticated=True,
                        )
                        parent_nom = str(
                            detail.get(
                                "parent_full_name"
                            ) or ""
                        ).strip()
                    except Exception:
                        parent_nom = ""
                self.input_parent.setText(parent_nom)
            else:
                self._eleve_courant = None
                self.input_eleve.clear()
                self.input_classe.clear()
                self.input_annee.clear()
                self.input_lieu.clear()
                self.input_telephone.clear()
                QMessageBox.warning(
                    self, "élève introuvable",
                    "Aucun élève trouvé pour ce matricule."
                )
        except Exception as e:
            QMessageBox.warning(
                self, "Erreur",
                f"Recherche élève impossible : {e}"
            )

    def on_enregistrer_abonnement(self):
        nom = self.input_eleve.text().strip()
        if not nom:
            QMessageBox.warning(
                self, "Champ requis",
                "Le nom et prénom de l'élève est obligatoire."
            )
            return

        frais_txt = (
            self.input_frais.text().strip()
            .replace(" ", "")
        )
        try:
            frais_val = (
                float(frais_txt) if frais_txt else 0
            )
        except ValueError:
            frais_val = 0

        payload = {
            "matricule": (
                self.input_matricule.text().strip() or None
            ),
            "eleve_nom_prenom": nom,
            "classe_id": self.combo_classe.currentData(),
            "school_year_id": self.combo_annee.currentData(),
            "lieu_residence": self.input_lieu.text().strip() or None,
            "telephone_parents": (
                self.input_telephone.text().strip() or None
            ),
            "bus_affecte": (
                self.combo_bus_abonnement.currentData()
            ),
            "frais_transport": frais_val,
        }

        try:
            if getattr(self, "editing_abonnement", None):
                self.api_client.request(
                    "PUT",
                    f"/api/transport/abonnements/{self.editing_abonnement}",
                    json=payload,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "POST",
                    "/api/transport/abonnements",
                    json=payload,
                    authenticated=True,
                )
            self.editing_abonnement = None
            QMessageBox.information(
                self, "Succès", "Abonnement enregistré avec succès."
            )
            self.input_matricule.clear()
            self.input_eleve.clear()
            self.input_classe.clear()
            self.input_annee.clear()
            self.input_lieu.clear()
            self.input_telephone.clear()
            self.combo_bus_abonnement.setCurrentIndex(0)
            self.input_frais.clear()
            self.load_abonnements()
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    def _abonnement_de_ligne(self, ligne):
        if ligne < 0:
            return None
        item_principal = self.table_abonnements.item(ligne, 0)
        return (
            item_principal.data(Qt.UserRole)
            if item_principal else None
        )

    def on_abonnement_selection_changed(self):
        ligne = self.table_abonnements.currentRow()
        abonnement = self._abonnement_de_ligne(ligne)
        if abonnement:
            self.tabs.setTabEnabled(1, True)
            self.ouvrir_paiement(abonnement, changer_onglet=False)

    def on_abonnement_double_click(self, item):
        abonnement = self._abonnement_de_ligne(item.row())
        if abonnement:
            self.tabs.setTabEnabled(1, True)
            self.ouvrir_paiement(abonnement, changer_onglet=True)

    # ---------------- ONGLET PAIEMENT ----------------

    def _creer_onglet_paiement(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        form = QFormLayout()
        self.label_eleve_paiement = QLabel("—")
        form.addRow("élève :", self.label_eleve_paiement)

        self.label_frais_paiement = QLabel("—")
        form.addRow("Frais de Transport :", self.label_frais_paiement)

        self.label_date_paiement = QLabel(
            QDate.currentDate().toString("dd/MM/yyyy")
        )
        form.addRow("Date de paiement :", self.label_date_paiement)

        layout.addLayout(form)

        layout.addWidget(QLabel("<b>Mois Scolaires</b>"))

        self.table_mois = QTableWidget(3, 10)
        self.table_mois.setHorizontalHeaderLabels(MOIS_SCOLAIRES)
        self.table_mois.verticalHeader().setVisible(False)
        self.table_mois.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )

        for col, mois in enumerate(MOIS_SCOLAIRES):
            self.table_mois.setItem(
                0, col, QTableWidgetItem(mois)
            )
            case = QCheckBox()
            case.stateChanged.connect(
                lambda state, m=mois: self.on_mois_change(m, state)
            )
            self.table_mois.setCellWidget(1, col, case)
            self.table_mois.setItem(2, col, QTableWidgetItem(""))

        self.table_mois.setRowHeight(0, 30)
        self.table_mois.setRowHeight(1, 30)
        self.table_mois.setRowHeight(2, 30)
        layout.addWidget(self.table_mois)

        self.label_total = QLabel("<h3>Montant Total Payé : 0 KMF</h3>")
        layout.addWidget(self.label_total)

        self.zone_historique = QWidget()
        layout_historique = QVBoxLayout(self.zone_historique)
        layout_historique.setContentsMargins(0, 0, 0, 0)
        self.table_historique = QTableWidget(0, 1)
        self.table_historique.setHorizontalHeaderLabels(
            ["Date de paiement"]
        )
        self.table_historique.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_historique.cellDoubleClicked.connect(
            self.on_historique_double_click
        )
        layout_historique.addWidget(
            QLabel("<b>Historique des paiements</b>")
        )
        layout_historique.addWidget(self.table_historique)
        self.zone_historique.setVisible(False)
        layout.addWidget(self.zone_historique)

        boutons = QHBoxLayout()
        boutons.addStretch()

        self.btn_historique_paiement = QPushButton("🔍 Historique")
        self.btn_historique_paiement.clicked.connect(
            self._basculer_historique_paiements
        )
        boutons.addWidget(self.btn_historique_paiement)

        self.btn_enregistrer_paiement = QPushButton("💾 Enregistrer")
        self.btn_enregistrer_paiement.clicked.connect(
            self.on_enregistrer_paiement
        )
        boutons.addWidget(self.btn_enregistrer_paiement)

        layout.addLayout(boutons)

        return widget

    def ouvrir_paiement(self, abonnement, changer_onglet=True):
        self.abonnement_courant = abonnement
        self.label_eleve_paiement.setText(
            abonnement.get("eleve_nom_prenom", "—")
        )
        frais = abonnement.get("frais_transport") or 0
        self.label_frais_paiement.setText(
            f"{int(frais):,} KMF".replace(",", " ") if frais else "—"
        )

        self._chargement_paiements = True
        mois_payes = abonnement.get("mois_payes") or []
        self._paiements_courants = self._charger_paiements_abonnement(
            abonnement.get("id")
        )
        dates_par_mois = {
            p.get("mois"): p.get("date_paiement") or ""
            for p in self._paiements_courants
        }

        for col, mois in enumerate(MOIS_SCOLAIRES):
            case = self.table_mois.cellWidget(1, col)
            case.setChecked(mois in mois_payes)
            date_item = self.table_mois.item(2, col)
            date_paiement = dates_par_mois.get(mois) or ""
            date_item.setText(
                date_paiement if mois in mois_payes else ""
            )

        self._chargement_paiements = False
        self._mettre_a_jour_total()
        self._charger_historique_paiements()
        self.tabs.setTabEnabled(1, True)
        if changer_onglet:
            self.tabs.setCurrentIndex(1)


    def _charger_paiements_abonnement(self, abonnement_id):
        try:
            reponse = self.api_client.request(
                "GET",
                f"/api/transport/abonnements/{abonnement_id}/paiements",
                authenticated=True,
            )
            return reponse or []
        except Exception:
            return []

    def _basculer_historique_paiements(self):
        """Affiche ou masque l'historique des paiements."""
        visible = not self.zone_historique.isVisible()
        self.zone_historique.setVisible(visible)
        if visible:
            self._charger_historique_paiements()

    def _charger_historique_paiements(self):
        if not self.abonnement_courant:
            return
        self._paiements_courants = self._charger_paiements_abonnement(
            self.abonnement_courant.get("id")
        )
        self.table_historique.setRowCount(0)
        groupes = {}
        for paiement in self._paiements_courants:
            date_paiement = paiement.get("date_paiement") or ""
            if not date_paiement:
                continue
            groupes.setdefault(date_paiement, []).append(paiement)
        def formater_date(valeur):
            try:
                from datetime import datetime
                return datetime.strptime(
                    valeur, "%Y-%m-%d"
                ).strftime("%d/%m/%Y")
            except Exception:
                return valeur

        for date_paiement in sorted(groupes):
            row = self.table_historique.rowCount()
            self.table_historique.insertRow(row)
            item = QTableWidgetItem(formater_date(date_paiement))
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            item.setData(Qt.UserRole, groupes[date_paiement])
            self.table_historique.setItem(row, 0, item)

    def on_historique_double_click(self, row, column):
        item = self.table_historique.item(row, 0)
        if not item:
            return
        paiements = item.data(Qt.UserRole)
        if paiements:
            self._ouvrir_recu_transport(paiements)

    def _ouvrir_recu_transport(self, paiements):
        abonnement = self.abonnement_courant or {}
        from PySide6.QtWidgets import QDialog, QVBoxLayout, QLabel
        from PySide6.QtGui import QPixmap
        from PySide6.QtCore import Qt as QtCore
        import os

        paiements_valides = [
            p for p in paiements if p.get("date_paiement")
        ]
        if not paiements_valides:
            return

        date_paiement = paiements_valides[0].get("date_paiement") or ""
        try:
            from datetime import datetime
            date_paiement = datetime.strptime(
                date_paiement, "%Y-%m-%d"
            ).strftime("%d/%m/%Y")
        except Exception:
            pass
        mois_payes = ", ".join(
            p.get("mois", "") for p in paiements_valides
        )
        total = sum(
            int(p.get("montant") or 0) for p in paiements_valides
        )
        numero_ordre = f"{len(self._paiements_courants):04d}"

        utilisateur = self._nom_utilisateur_connecte()

        dialog = QDialog(self)
        dialog.setWindowTitle("Reçu de paiement - Transport")
        dialog.setFixedSize(420, 640)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(20, 20, 20, 20)


        lignes_mois = [
            (
                f"{p.get('mois', '')} : "
                f"{int(p.get('montant') or 0):,} KMF".replace(",", " ")
            )
            for p in paiements_valides
        ]

        total_texte = f"{total:,}".replace(",", " ")

        from pathlib import Path
        logo_path = (
            Path(__file__).resolve().parent.parent
            / "assets" / "images"
            / "logo_enoumeco_transparent.png"
        )
        logo_uri = logo_path.as_uri() if logo_path.is_file() else ""

        contenu = f"""
<div style='text-align:center; font-family:Arial; margin:0; padding:0;'>
    <img src='{logo_uri}' width='250' style='margin:0; padding:0; display:block;'><br>
    <div style='font-size:18pt; line-height:1.3;'>
        École de la Nouvelle Méthode de l'Enseignement<br>
        Coranique &amp; Franco-Arabe<br>
        Tél : 7732080 - 3332080 — Moroni Magoudjou
    </div>
    <div style='font-size:20pt; font-weight:bold; margin:10px 0;'>
        REÇU TRANSPORT
    </div>
</div>
<hr style='margin:2px 0;'>
<table width='100%' style='width:100%;' cellpadding='1' cellspacing='0'
    style='font-size:16pt; font-family:Arial;'>
    <tr><td><b>Élève :</b> {abonnement.get('eleve_nom_prenom', '—')}</td></tr>
    <tr><td>
        <b>Matricule :</b> {abonnement.get('matricule', '—')}
        &nbsp;&nbsp;
        <b>Classe :</b> {self._nom_classe(abonnement.get('classe_id'))}
    </td></tr>
    <tr><td>
        <b>Bus affecté :</b> {abonnement.get('bus_affecte', '—')}
        &nbsp;&nbsp;
        <b>Date :</b> {date_paiement}
    </td></tr>
</table>
<hr style='margin:2px 0;'>
<div style='font-size:16pt; font-family:Arial;'>
    <b>Mois payés :</b><br>
    {'<br>'.join(lignes_mois) or 'Aucun mois'}
</div>
<hr style='margin:2px 0;'>
<div style='text-align:center; font-size:16pt;
    font-weight:bold; font-family:Arial;'>
    MONTANT TOTAL PAYÉ : {total_texte} KMF
</div>
<div style='text-align:center; font-size:16pt; font-family:Arial; margin-top:3px;'>
    Montant payé en lettres : <b>{nombre_en_lettres(int(total))} francs comoriens</b>
</div>
<hr style='margin:2px 0;'>
<table width='100%' style='width:100%;' cellpadding='1' cellspacing='0'
    style='font-size:16pt; font-family:Arial;'>
    <tr>
        <td><b>Caissier(e) :</b> {utilisateur or '—'}</td>
        <td></td>
    </tr>
    <tr>
        <td colspan='2' align='center'>
            <b>N° d'ordre :</b> {numero_ordre}
        </td>
    </tr>
    <tr><td colspan='2' style='height:5cm;'></td></tr>
    <tr><td colspan='2'>Signature : ____________________</td></tr>
</table>
"""
        contenu_apercu = (
            contenu
            .replace("font-size:18pt", "font-size:11pt")
            .replace("font-size:20pt", "font-size:13pt")
            .replace("font-size:16pt", "font-size:10pt")
            .replace("width='250'", "width='120'")
        )
        label = QLabel(contenu_apercu.replace(",", " "))
        label.setTextFormat(QtCore.TextFormat.RichText)
        label.setWordWrap(True)
        layout.addWidget(label)

        from PySide6.QtWidgets import QPushButton, QHBoxLayout
        from PySide6.QtPrintSupport import QPrinter, QPrintDialog
        from PySide6.QtGui import QTextDocument

        bouton_imprimer = QPushButton("🖨️ Imprimer")
        bouton_imprimer.clicked.connect(
            lambda: self._imprimer_recu_transport(contenu)
        )
        ligne_impression = QHBoxLayout()
        ligne_impression.addStretch()
        ligne_impression.addWidget(bouton_imprimer)
        ligne_impression.addStretch()
        layout.addLayout(ligne_impression)

        dialog.exec()

    def _nom_utilisateur_connecte(self):
        """Nom de l'utilisateur connecte (fullname, sinon username)."""
        if getattr(self, "_nom_caissier_cache", None):
            return self._nom_caissier_cache
        try:
            user = self.api_client.request(
                "GET",
                "/api/users/me",
                authenticated=True,
            ) or {}
            nom = str(
                user.get("fullname") or user.get("username") or ""
            ).strip()
        except Exception:
            nom = ""
        if nom:
            self._nom_caissier_cache = nom
        return nom

    def _imprimer_recu_transport(self, contenu_html):
        from PySide6.QtPrintSupport import QPrinter, QPrintDialog
        from PySide6.QtGui import QTextDocument, QPageLayout, QPageSize
        from PySide6.QtCore import QSizeF, QMarginsF

        imprimante = QPrinter(QPrinter.PrinterMode.HighResolution)
        imprimante.setFullPage(True)
        imprimante.setPageSize(
            QPageSize(
                QSizeF(79.5, 297),
                QPageSize.Unit.Millimeter,
            )
        )
        imprimante.setPageMargins(
            QMarginsF(5, 0, 5, 3),
            QPageLayout.Unit.Millimeter,
        )
        dialogue = QPrintDialog(imprimante, self)
        if dialogue.exec() == QPrintDialog.DialogCode.Accepted:
            document = QTextDocument()
            document.setHtml(contenu_html.replace(",", " "))
            document.setDocumentMargin(0)
            document.setPageSize(
                imprimante.pageRect(
                    QPrinter.Unit.DevicePixel
                ).size()
            )
            document.print_(imprimante)
    def on_enregistrer_paiement(self):
        if not self.abonnement_courant:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Veuillez d'abord sélectionner un élève dans l'onglet "
                "Abonnement (double-clic sur sa ligne)."
            )
            return

        abonnement_id = self.abonnement_courant.get("id")
        frais = self.abonnement_courant.get("frais_transport") or 0

        mois_coches = [
            MOIS_SCOLAIRES[col]
            for col in range(10)
            if self.table_mois.cellWidget(1, col).isChecked()
        ]

        if not mois_coches:
            QMessageBox.warning(
                self,
                "Aucun mois sélectionné",
                "Veuillez cocher au moins un mois scolaire."
            )
            return

        erreurs = []
        dates_par_mois = {
            p.get("mois"): p.get("date_paiement") or ""
            for p in self._paiements_courants
        }
        for mois in mois_coches:
            date_existante = dates_par_mois.get(mois) or ""
            payload = {
                "abonnement_id": abonnement_id,
                "mois": mois,
                "date_paiement": (
                    date_existante
                    or QDate.currentDate().toString("yyyy-MM-dd")
                ),
                "montant": frais,
            }
            try:
                self.api_client.request(
                    "POST",
                    "/api/transport/paiements",
                    json=payload,
                    authenticated=True,
                )
            except Exception as error:
                erreurs.append(f"{mois} : {error}")

        if erreurs:
            QMessageBox.critical(
                self,
                "Erreur",
                "Certains paiements n'ont pas été enregistrés :\n"
                + "\n".join(erreurs),
            )
        else:
            QMessageBox.information(
                self,
                "Succès",
                f"Paiement enregistré pour {len(mois_coches)} mois : "
                + ", ".join(mois_coches),
            )

        self._charger_historique_paiements()
        self.load_abonnements()

    def on_mois_change(self, mois, state):
        if (
            self._chargement_paiements
            or not self.abonnement_courant
            or not self.tabs.isTabEnabled(1)
        ):
            return

        abonnement_id = self.abonnement_courant.get("id")
        frais = self.abonnement_courant.get("frais_transport") or 0
        coche = bool(state)

        col = MOIS_SCOLAIRES.index(mois)
        date_item = self.table_mois.item(2, col)

        payload = {
            "abonnement_id": abonnement_id,
            "mois": mois,
            "date_paiement": (
                QDate.currentDate().toString("yyyy-MM-dd")
                if coche else None
            ),
            "montant": frais if coche else 0,
        }

        try:
            self.api_client.request(
                "POST",
                "/api/transport/paiements",
                json=payload,
                authenticated=True,
            )
            date_item.setText(
                QDate.currentDate().toString("dd/MM/yyyy")
                if coche else ""
            )
            self._mettre_a_jour_total()
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))
            # Annuler visuellement
            self._chargement_paiements = True
            self.table_mois.cellWidget(1, col).setChecked(not coche)
            self._chargement_paiements = False

    def _mettre_a_jour_total(self):
        if not self.abonnement_courant:
            return
        frais = self.abonnement_courant.get("frais_transport") or 0
        nb_coches = sum(
            1 for col in range(10)
            if self.table_mois.cellWidget(1, col).isChecked()
        )
        total = frais * nb_coches
        self.label_total.setText(
            f"<h3>Montant Total Payé : "
            f"{int(total):,} KMF</h3>".replace(",", " ")
        )

    def _creer_onglet_situation(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        layout.addWidget(
            QLabel(
                "<h3>Situation Financi\u00e8re des Bus</h3>"
            )
        )

        boutons = QHBoxLayout()
        boutons.addStretch()
        btn_pdf = QPushButton("Exporter en PDF")
        btn_pdf.clicked.connect(
            self._exporter_situation_pdf
        )
        boutons.addWidget(btn_pdf)
        layout.addLayout(boutons)

        self.table_situation = QTableWidget()
        self.table_situation.setColumnCount(5)
        self.table_situation.setHorizontalHeaderLabels(
            [
                "Immatriculation",
                "Total Abonnement",
                "Total Assurance + Visite",
                "Total Carburant",
                "Total M\u00e9canique",
            ]
        )
        self.table_situation.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_situation.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        layout.addWidget(self.table_situation)

        self.load_situation()
        return widget

    def load_situation(self):
        self.table_situation.setRowCount(0)
        try:
            data = self.api_client.request(
                "GET",
                "/api/transport/situation-financiere",
                authenticated=True,
            )
            if isinstance(data, list):
                for x in data:
                    row = self.table_situation.rowCount()
                    self.table_situation.insertRow(row)

                    def fmt(v):
                        return (
                            f"{int(v):,} KMF".replace(
                                ",", " "
                            )
                            if v else ""
                        )

                    valeurs = [
                        x.get("immatriculation", ""),
                        fmt(x.get("total_abonnement")),
                        fmt(
                            x.get(
                                "total_assurance_visite"
                            )
                        ),
                        fmt(x.get("total_carburant")),
                        fmt(x.get("total_mecanique")),
                    ]
                    for col, val in enumerate(valeurs):
                        item = QTableWidgetItem(str(val))
                        item.setTextAlignment(
                            Qt.AlignCenter | Qt.AlignVCenter
                        )
                        self.table_situation.setItem(
                            row, col, item
                        )
                total_abonnement = sum(
                    x.get("total_abonnement") or 0
                    for x in data
                )
                total_assurance_visite = sum(
                    x.get(
                        "total_assurance_visite"
                    ) or 0
                    for x in data
                )
                total_carburant = sum(
                    x.get("total_carburant") or 0
                    for x in data
                )
                total_mecanique = sum(
                    x.get("total_mecanique") or 0
                    for x in data
                )
                row = self.table_situation.rowCount()
                self.table_situation.insertRow(row)
                label = QTableWidgetItem("TOTAL")
                label.setBackground(
                    QBrush(QColor("#006400"))
                )
                label.setForeground(
                    QBrush(QColor("#FFFFFF"))
                )
                police = QFont()
                police.setBold(True)
                label.setFont(police)
                label.setTextAlignment(
                    Qt.AlignCenter | Qt.AlignVCenter
                )
                self.table_situation.setItem(
                    row, 0, label
                )
                totaux = [
                    total_abonnement,
                    total_assurance_visite,
                    total_carburant,
                    total_mecanique,
                ]
                for col, total in enumerate(totaux):
                    cellule = QTableWidgetItem(
                        f"{int(total):,} KMF".replace(",", " ")
                    )
                    cellule.setTextAlignment(
                        Qt.AlignCenter | Qt.AlignVCenter
                    )
                    if col == 0:
                        cellule.setForeground(
                            QBrush(
                                QColor("#006400")
                            )
                        )
                    else:
                        cellule.setForeground(
                            QBrush(
                                QColor("#CC0000")
                            )
                        )
                    cellule.setFont(police)
                    self.table_situation.setItem(
                        row, col + 1, cellule
                    )
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible de charger la situation "
                "financi\u00e8re.\n\n" + str(error)
            )

    def _exporter_situation_pdf(self):
        table = self.table_situation
        if table.rowCount() == 0:
            QMessageBox.information(
                self, "Export PDF",
                "Aucune ligne \u00e0 exporter."
            )
            return
        entetes = ""
        for col in range(table.columnCount()):
            entetes += (
                "<th>"
                + table.horizontalHeaderItem(col).text()
                + "</th>"
            )
        lignes_html = ""
        for r in range(table.rowCount()):
            cellules = ""
            for col in range(table.columnCount()):
                item = table.item(r, col)
                cellules += (
                    "<td>"
                    + (item.text() if item else "")
                    + "</td>"
                )
            lignes_html += f"<tr>{cellules}</tr>"
        html = f"""
        <h2>Situation Financi\u00e8re des Bus</h2>
        <table border="1" cellspacing="0" cellpadding="4">
        <tr>{entetes}</tr>
        {lignes_html}
        </table>
        """
        try:
            from PySide6.QtPrintSupport import QPrinter
            from PySide6.QtGui import QTextDocument
            from PySide6.QtWidgets import QFileDialog
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            chemin, _ = QFileDialog.getSaveFileName(
                self, "Enregistrer le PDF",
                "situation_financiere_bus.pdf",
                "Fichiers PDF (*.pdf)"
            )
            if not chemin:
                return
            if not chemin.lower().endswith(".pdf"):
                chemin += ".pdf"
            printer.setOutputFileName(chemin)
            doc = QTextDocument()
            doc.setHtml(html)
            doc.print_(printer)
            QMessageBox.information(
                self, "Export PDF",
                "PDF export\u00e9 avec succ\u00e8s :\n"
                + chemin
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible d'exporter en PDF.\n\n"
                + str(error)
            )

    def _creer_onglet_convocation(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        barre = QHBoxLayout()
        self.btn_generer_convocations = QPushButton(
            "\U0001F4C4 G\u00e9n\u00e9rer les convocations"
        )
        self.btn_generer_convocations.clicked.connect(
            self.on_generer_convocations
        )
        barre.addWidget(self.btn_generer_convocations)
        barre.addStretch()
        layout.addLayout(barre)
        self.label_convocation_info = QLabel(
            "G\u00e9n\u00e8re les convocations des \u00e9l\u00e8ves "
            "\u00e0 l\'\u00e9tat Non pay\u00e9."
        )
        layout.addWidget(self.label_convocation_info)
        layout.addStretch()
        return widget

    def on_generer_convocations(self):
        from datetime import date
        aujourd_hui = date.today()
        noms_mois = {
            1: "Janvier", 2: "F\u00e9vrier", 3: "Mars",
            4: "Avril", 5: "Mai", 6: "Juin", 7: "Juillet",
            8: "Ao\u00fbt", 9: "Septembre", 10: "Octobre",
            11: "Novembre", 12: "D\u00e9cembre",
        }
        mois_courant = noms_mois[aujourd_hui.month]
        if mois_courant in MOIS_SCOLAIRES:
            idx_courant = MOIS_SCOLAIRES.index(mois_courant)
        else:
            idx_courant = len(MOIS_SCOLAIRES)
        mois_suivant_num = aujourd_hui.month % 12 + 1
        annee_echeance = (
            aujourd_hui.year + 1
            if aujourd_hui.month == 12
            else aujourd_hui.year
        )
        mois_suivant = noms_mois[mois_suivant_num]
        abonnements = getattr(self, "abonnements_data", []) or []
        convocations = []
        for a in abonnements:
            etat = str(
                a.get("etat_paiement") or ""
            ).strip().lower()
            if etat != "non pay\u00e9":
                continue
            frais = float(a.get("frais_transport") or 0)
            mois_payes = a.get("mois_payes") or []
            impayes = [
                m for m in MOIS_SCOLAIRES
                if m not in mois_payes
                and MOIS_SCOLAIRES.index(m) < idx_courant
            ]
            if not impayes:
                continue
            convocations.append((a, impayes, frais))
        if not convocations:
            QMessageBox.warning(
                self, "Liste vide",
                "Aucun \u00e9l\u00e8ve \u00e0 l\'\u00e9tat "
                "Non pay\u00e9 avec des mois impay\u00e9s.",
            )
            return
        if convocations:
            a0, imp0, frais0 = convocations[0]
            nom0 = a0.get("eleve_nom_prenom") or ""
            try:
                data0 = self.api_client.request(
                    "GET",
                    "/api/students",
                    params={"search": nom0, "limit": 10},
                    authenticated=True,
                )
                eleves0 = (
                    data0 if isinstance(data0, list)
                    else data0.get(
                        "results", data0.get("items", [])
                    )
                )
                print(
                    "[DEBUG] Recherche:", nom0,
                    "| resultats:", len(eleves0),
                )
                mots = nom0.split()
                for terme in (
                    [nom0] + mots
                ):
                    try:
                        d = self.api_client.request(
                            "GET",
                            "/api/students",
                            params={
                                "search": terme,
                                "limit": 10,
                            },
                            authenticated=True,
                        )
                        el = (
                            d if isinstance(d, list)
                            else d.get(
                                "results",
                                d.get("items", []),
                            )
                        )
                        print(
                            "[DEBUG] Terme:", terme,
                            "| resultats:", len(el),
                        )
                        for e in el:
                            print(
                                "[DEBUG]   Eleve:",
                                e.get("id"),
                                e.get("matricule"),
                                e.get("nom"),
                                e.get("prenom"),
                                "parent=",
                                e.get(
                                    "parent_full_name"
                                ),
                            )
                    except Exception as e:
                        print(
                            "[DEBUG] Erreur terme:",
                            terme, e,
                        )
                for e0 in eleves0:
                    print(
                        "[DEBUG] Eleve:",
                        e0.get("id"),
                        e0.get("matricule"),
                        e0.get("nom"),
                        e0.get("prenom"),
                        "parent=",
                        e0.get("parent_full_name"),
                    )
            except Exception as e0:
                print("[DEBUG] Erreur recherche:", e0)
        self._generer_convocations_transport(
            convocations, mois_suivant, annee_echeance
        )

    def _generer_convocations_transport(
        self, convocations, mois_suivant, annee_echeance
    ):
        from pathlib import Path
        from PySide6.QtCore import QUrl
        document = QTextDocument()
        html = "<html><body>"
        for index, (a, impayes, frais) in enumerate(convocations):
            if index > 0 and index % 5 == 0:
                html += (
                    '<div style="page-break-before: always">'
                    "</div>"
                )
            montant_total = frais * len(impayes)
            mois_texte = ", ".join(impayes)
            nom = a.get("eleve_nom_prenom") or ""
            classe = self._nom_classe(a.get("classe_id"))
            parent_nom = ""
            try:
                termes = nom.split()
                terme_recherche = (
                    termes[0] if termes else nom
                )
                data = self.api_client.request(
                    "GET",
                    "/api/students",
                    params={
                        "search": terme_recherche,
                        "limit": 10,
                    },
                    authenticated=True,
                )
                eleves = (
                    data if isinstance(data, list)
                    else data.get(
                        "results", data.get("items", [])
                    )
                )
                eleve_trouve = None
                for e in eleves:
                    nom_eleve = (
                        str(e.get("nom") or "")
                        + " "
                        + str(e.get("prenom") or "")
                    ).strip().lower()
                    if nom_eleve == nom.strip().lower():
                        eleve_trouve = e
                        break
                if eleve_trouve is None and eleves:
                    eleve_trouve = eleves[0]
                if eleve_trouve:
                    print(
                        "[DEBUG] Eleve convocation:",
                        eleve_trouve.get("id"),
                        eleve_trouve.get("matricule"),
                        "parent_liste=",
                        eleve_trouve.get(
                            "parent_full_name"
                        ),
                    )
                    parent_nom = str(
                        eleve_trouve.get(
                            "parent_full_name"
                        ) or ""
                    ).strip()
                    if not parent_nom:
                        try:
                            detail = self.api_client.request(
                                "GET",
                                f"/api/students/"
                                f"{eleve_trouve.get('id')}/",
                                authenticated=True,
                            )
                            parent_nom = str(
                                detail.get(
                                    "parent_full_name"
                                ) or ""
                            ).strip()
                            print(
                                "[DEBUG] Detail parent:",
                                detail.get(
                                    "parent_full_name"
                                ),
                            )
                        except Exception:
                            parent_nom = ""
                    if not parent_nom:
                        print(
                            "[DEBUG] Cles parent:",
                            [
                                k for k in eleve_trouve
                                if "parent" in k.lower()
                                or "tuteur" in k.lower()
                            ],
                        )
            except Exception:
                parent_nom = ""
            if not parent_nom:
                parent_nom = (
                    "le parent de l\u2019\u00e9l\u00e8ve "
                    + nom
                )
            html += (
                '<div style="border: 2pt double #000000; '
                'padding: 12px; margin-bottom: 12px;">'
                '<table width="100%"><tr>'
                '<td width="25%">'
                '<img src="assets/images/logo_enoumeco_transparent.png" '
                'width="60">'
                '</td>'
                '<td align="center">'
                '<h2 style="text-decoration: underline; '
                'border: 2pt double #000000; padding: 6px;">'
                'Avis aux parents d\u2019\u00e9l\u00e8ves</h2>'
                '</td>'
                '<td width="25%" align="right">'
                '<img src="assets/images/logo_arabe_transparent.png" '
                'width="60">'
                '</td>'
                '</tr></table>'
                '<p style="margin-top:8px">'
                'A Monsieur/Madame <i>' + parent_nom + '</i>, '
                'sauf erreur, vous \u00eates invit\u00e9s \u00e0 r\u00e9gler '
                'le Frais de transport de l\u2019\u00e9l\u00e8ve '
                f'<b>{nom}</b>, de la classe de <b>{classe}</b>, '
                'pour le(s) mois de <b>' + mois_texte + '</b>, '
                'avant le <b>25 ' + mois_suivant + ' '
                + str(annee_echeance) + '</b>, le montant de <b>'
                + f"{montant_total:,.0f}".replace(",", " ")
                + ' KMF</b>.'
                '</p>'
                '<p align="right" style="margin-top:8px; '
                'font-size:14pt; font-style:italic;">'
                'Merci de votre compr\u00e9hension.</p>'
                '</div><hr>'
            )
        html += "</body></html>"
        document.setBaseUrl(
            QUrl.fromLocalFile(
                str(Path(__file__).resolve().parent)
            )
        )
        document.setHtml(html)
        printer = QPrinter(
            QPrinter.PrinterMode.HighResolution
        )
        printer.setPageSize(
            QPageSize(QPageSize.PageSizeId.A4)
        )
        apercu = QPrintPreviewDialog(printer, self)
        apercu.paintRequested.connect(document.print_)
        apercu.exec()

    # ---------------- ONGLET GESTION DES BUS ----------------

    def _creer_onglet_bus(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        layout.addWidget(QLabel("<h3>🚌 Gestion des Bus</h3>"))

        form = QFormLayout()
        self.input_immatriculation = QLineEdit()
        self.input_immatriculation.setPlaceholderText(
            "Exemple : 1234 AB 567"
        )
        form.addRow("N° d'Immatriculation :", self.input_immatriculation)

        self.input_chauffeur = QLineEdit()
        self.input_chauffeur.setPlaceholderText(
            "Nom et prnom du chauffeur"
        )
        form.addRow(
            "Nom et Prnom du chauffeur :", self.input_chauffeur
        )

        self.input_tel_chauffeur = QLineEdit()
        self.input_tel_chauffeur.setPlaceholderText(
            "Exemple : 342-80-95"
        )
        form.addRow("N Tél :", self.input_tel_chauffeur)

        self.input_frais_assurance = QLineEdit()
        self.input_frais_assurance.setPlaceholderText(
            "Exemple : 150000 (KMF)"
        )
        form.addRow(
            "Frais d'assurance (KMF) :", self.input_frais_assurance
        )

        self.date_operation_assurance = QDateEdit()
        self.date_operation_assurance.setCalendarPopup(True)
        self.date_operation_assurance.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Date d'Opération :", self.date_operation_assurance
        )

        self.date_edition_assurance = QDateEdit()
        self.date_edition_assurance.setCalendarPopup(True)
        self.date_edition_assurance.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Date d'Edition Assurance :",
            self.date_edition_assurance,
        )

        self.date_expiration_assurance = QDateEdit()
        self.date_expiration_assurance.setCalendarPopup(True)
        self.date_expiration_assurance.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Date d'Expiration d'assurance :",
            self.date_expiration_assurance,
        )

        self.input_frais_visite = QLineEdit()
        self.input_frais_visite.setPlaceholderText(
            "Exemple : 50000 (KMF)"
        )
        form.addRow(
            "Frais du Visite (KMF) :", self.input_frais_visite
        )

        self.date_operation_visite = QDateEdit()
        self.date_operation_visite.setCalendarPopup(True)
        self.date_operation_visite.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Date d'Opération :", self.date_operation_visite
        )

        self.date_edition_visite = QDateEdit()
        self.date_edition_visite.setCalendarPopup(True)
        self.date_edition_visite.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Date d'Edition du Visite :",
            self.date_edition_visite,
        )

        self.date_expiration_visite = QDateEdit()
        self.date_expiration_visite.setCalendarPopup(True)
        self.date_expiration_visite.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Date d'expiration du Visite :",
            self.date_expiration_visite,
        )

        layout.addLayout(form)

        boutons = QHBoxLayout()
        boutons.addStretch()
        btn_enregistrer_bus = QPushButton("💾 Enregistrer")
        btn_enregistrer_bus.clicked.connect(self.on_enregistrer_bus)
        boutons.addWidget(btn_enregistrer_bus)
        layout.addLayout(boutons)

        self.table_bus = QTableWidget()
        self.table_bus.setColumnCount(11)
        self.table_bus.setHorizontalHeaderLabels(
            [
                "N° Immatriculation",
                "Chauffeur",
                "N Tél",
                "Frais Assurance",
                "Date Opération (Assurance)",
                "Assurance (dition)",
                "Assurance (Expiration)",
                "Frais Visite",
                "Date Opération (Visite)",
                "Visite (dition)",
                "Visite (Expiration)",
            ]
        )
        self.table_bus.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_bus.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table_bus.itemSelectionChanged.connect(
            self.on_bus_selection_changed
        )
        boutons_buses = QHBoxLayout()
        boutons_buses.addStretch()
        btn_mod_buses = QPushButton("✏️ Modifier")
        btn_mod_buses.clicked.connect(
            lambda _, t=self.table_bus, r="buses":
            self.on_modifier_generique(t, r)
        )
        btn_sup_buses = QPushButton("🗑️ Supprimer")
        btn_sup_buses.clicked.connect(
            lambda _, t=self.table_bus, r="buses":
            self.on_supprimer_generique(t, r)
        )
        boutons_buses.addWidget(btn_mod_buses)
        boutons_buses.addWidget(btn_sup_buses)
        layout.addLayout(boutons_buses)

        layout.addWidget(self.table_bus)

        self.label_total_bus = QLabel(
            "<h3>Total Frais Assurance + Frais Visite : 0 KMF</h3>"
        )
        layout.addWidget(self.label_total_bus)

        self.load_buses()
        return widget

    def load_buses(self):
        self.table_bus.setRowCount(0)
        import datetime
        aujourdhui = datetime.date.today()
        limite = aujourdhui + datetime.timedelta(days=5)

        def expire_bientot(txt):
            try:
                return (
                    datetime.date.fromisoformat(str(txt)[:10]) <= limite
                )
            except Exception:
                return False
        try:
            data = self.api_client.request(
                "GET", "/api/transport/buses", authenticated=True
            )
            if isinstance(data, list):
                combo_bus = getattr(
                    self, "combo_bus_abonnement", None
                )
                if combo_bus is not None:
                    courant = combo_bus.currentData()
                    combo_bus.blockSignals(True)
                    combo_bus.clear()
                    combo_bus.addItem(
                        "-- Sélectionner --", None
                    )
                    for b in data:
                        imm = b.get(
                            "immatriculation", ""
                        )
                        if imm:
                            combo_bus.addItem(imm, imm)
                    if courant:
                        idx = combo_bus.findData(courant)
                        if idx >= 0:
                            combo_bus.setCurrentIndex(idx)
                    combo_bus.blockSignals(False)
                for b in data:
                    row = self.table_bus.rowCount()
                    self.table_bus.insertRow(row)

                    def fmt(d):
                        txt = str(d or "")[:10]
                        if txt:
                            try:
                                an, mois, jour = txt.split("-")
                                return f"{jour}/{mois}/{an}"
                            except Exception:
                                return txt
                        return ""

                    def fmt_montant(v):
                        return (
                            f"{int(v):,} KMF".replace(",", " ")
                            if v else ""
                        )

                    valeurs = [
                        b.get("immatriculation", ""),
                        b.get("chauffeur", ""),
                        b.get("telephone", "") or "",
                        fmt_montant(b.get("frais_assurance")),
                        fmt(b.get("date_operation_assurance")),
                        fmt(b.get("date_edition_assurance")),
                        fmt(b.get("date_expiration_assurance")),
                        fmt_montant(b.get("frais_visite")),
                        fmt(b.get("date_operation_visite")),
                        fmt(b.get("date_edition_visite")),
                        fmt(b.get("date_expiration_visite")),
                    ]
                    for col, val in enumerate(valeurs):
                        item = QTableWidgetItem(str(val))
                        item.setTextAlignment(
                            Qt.AlignCenter | Qt.AlignVCenter
                        )
                        if col == 0:
                            item.setData(Qt.UserRole, b)
                        self.table_bus.setItem(row, col, item)

                    for col, cle in (
                        (6, "date_expiration_assurance"),
                        (10, "date_expiration_visite"),
                    ):
                        if expire_bientot(b.get(cle)):
                            it = self.table_bus.item(row, col)
                            if it:
                                it.setForeground(
                                    QBrush(QColor("#CC0000"))
                                )
                                police = QFont()
                                police.setBold(True)
                                it.setFont(police)
            self._maj_total_bus()
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible de charger les bus.\n\n" + str(error)
            )

    def _activer_onglets_bus(self, bus):
        self.bus_courant = bus
        immatriculation = bus.get("immatriculation", "—")
        self.label_immat_carburant.setText(immatriculation)
        self.label_immat_mecanique.setText(immatriculation)
        self._activer_onglets_bus_tabs()
        self.load_carburants()
        self.load_mecaniques()

    def on_bus_selection_changed(self):
        ligne = self.table_bus.currentRow()
        if ligne < 0:
            return
        item = self.table_bus.item(ligne, 0)
        bus = item.data(Qt.UserRole) if item else None
        if bus:
            self._activer_onglets_bus(bus)

    def on_enregistrer_bus(self):
        immatriculation = self.input_immatriculation.text().strip()
        chauffeur = self.input_chauffeur.text().strip()

        if not immatriculation or not chauffeur:
            QMessageBox.warning(
                self,
                "Champ requis",
                "L'immatriculation et le chauffeur sont obligatoires."
            )
            return

        payload = {
            "immatriculation": immatriculation,
            "chauffeur": chauffeur,
            "telephone": self.input_tel_chauffeur.text().strip() or None,
            "date_edition_assurance": (
                self.date_edition_assurance.date().toString("yyyy-MM-dd")
            ),
            "date_expiration_assurance": (
                self.date_expiration_assurance.date().toString(
                    "yyyy-MM-dd"
                )
            ),
            "date_edition_visite": (
                self.date_edition_visite.date().toString("yyyy-MM-dd")
            ),
            "date_expiration_visite": (
                self.date_expiration_visite.date().toString("yyyy-MM-dd")
            ),
            "frais_assurance": (
                float(self.input_frais_assurance.text().strip())
                if self.input_frais_assurance.text().strip()
                else None
            ),
            "date_operation_assurance": (
                self.date_operation_assurance.date().toString(
                    "yyyy-MM-dd"
                )
            ),
            "frais_visite": (
                float(self.input_frais_visite.text().strip())
                if self.input_frais_visite.text().strip()
                else None
            ),
            "date_operation_visite": (
                self.date_operation_visite.date().toString("yyyy-MM-dd")
            ),
        }

        try:
            if getattr(self, "editing_bus", None):
                self.api_client.request(
                    "PUT",
                    f"/api/transport/buses/{self.editing_bus}",
                    json=payload,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "POST",
                    "/api/transport/buses",
                    json=payload,
                    authenticated=True,
                )
            self.load_buses()
            self.editing_bus = None

            QMessageBox.information(
                self, "Succès", "Bus enregistré avec succès."
            )
            self.input_immatriculation.clear()
            self.input_chauffeur.clear()
            self.input_tel_chauffeur.clear()
            self.input_frais_assurance.clear()
            self.input_frais_visite.clear()
            self.load_buses()
            self.load_buses()
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))


# ---------------- ONGLET CARBURANT ----------------

    def _creer_onglet_carburant(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        layout.addWidget(
            QLabel("<h3>? Etat Carburant du Bus</h3>")
        )

        form = QFormLayout()
        self.label_immat_carburant = QLabel("—")
        form.addRow("N° d'Immatriculation :", self.label_immat_carburant)

        self.input_volume = QLineEdit()
        self.input_volume.setPlaceholderText("Exemple : 50")
        form.addRow("Volume Carburant (Litre) :", self.input_volume)

        self.input_frais_carburant = QLineEdit()
        self.input_frais_carburant.setPlaceholderText(
            "Exemple : 250000 (KMF)"
        )
        form.addRow(
            "Prix Unitaire du carburant (KMF) :",
            self.input_frais_carburant
        )

        self.date_recharge = QDateEdit()
        self.date_recharge.setCalendarPopup(True)
        self.date_recharge.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Dernière Recharge du Carburant :", self.date_recharge
        )

        self.input_kilometrage = QLineEdit()
        self.input_kilometrage.setPlaceholderText(
            "Exemple : 125000"
        )
        form.addRow("Kilométrage :", self.input_kilometrage)

        self.input_montant_carburant = QLineEdit()
        self.input_montant_carburant.setPlaceholderText(
            "Calcul automatique : Volume x Prix Unitaire"
        )
        self.input_montant_carburant.setReadOnly(True)
        form.addRow(
            "Montant Total payé (KMF) :",
            self.input_montant_carburant,
        )

        # Calcul automatique du montant total
        self.input_volume.textChanged.connect(
            self._calculer_montant_carburant
        )
        self.input_frais_carburant.textChanged.connect(
            self._calculer_montant_carburant
        )

        layout.addLayout(form)

        boutons = QHBoxLayout()
        boutons.addStretch()
        btn = QPushButton("💾 Enregistrer")
        btn.clicked.connect(self.on_enregistrer_carburant)
        boutons.addWidget(btn)
        layout.addLayout(boutons)

        layout.addWidget(QLabel("<b>Table Transport</b>"))
        self.table_carburant = QTableWidget()
        self.table_carburant.setColumnCount(6)
        self.table_carburant.setHorizontalHeaderLabels(
            [
                "Volume (L)",
                "Prix Unitaire",
                "Kilométrage",
                "Dernière Recharge",
                "Montant Total payé",
                "Immatriculation",
            ]
        )
        self.table_carburant.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_carburant.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        filtre_periode = QHBoxLayout()
        self.chk_periode_carburant = QCheckBox(
            "Filtrer par p\u00e9riode"
        )
        self.chk_periode_carburant.toggled.connect(
            lambda _: self._filtrer_carburants()
        )
        filtre_periode.addWidget(
            self.chk_periode_carburant
        )
        filtre_periode.addWidget(QLabel("Du :"))
        self.date_debut_carburant = QDateEdit()
        self.date_debut_carburant.setCalendarPopup(True)
        self.date_debut_carburant.setDisplayFormat(
            "dd/MM/yyyy"
        )
        self.date_debut_carburant.dateChanged.connect(
            lambda _: self._filtrer_carburants()
        )
        filtre_periode.addWidget(
            self.date_debut_carburant
        )
        filtre_periode.addWidget(QLabel("Au :"))
        self.date_fin_carburant = QDateEdit()
        self.date_fin_carburant.setCalendarPopup(True)
        self.date_fin_carburant.setDisplayFormat(
            "dd/MM/yyyy"
        )
        self.date_fin_carburant.dateChanged.connect(
            lambda _: self._filtrer_carburants()
        )
        filtre_periode.addWidget(
            self.date_fin_carburant
        )
        btn_reset_periode = QPushButton(
            "R\u00e9initialiser"
        )
        btn_reset_periode.clicked.connect(
            self._reinitialiser_periode_carburant
        )
        filtre_periode.addWidget(btn_reset_periode)
        filtre_periode.addStretch()
        layout.addLayout(filtre_periode)

        boutons_carburants = QHBoxLayout()
        boutons_carburants.addStretch()
        btn_mod_carburants = QPushButton("✏️ Modifier")
        btn_mod_carburants.clicked.connect(
            lambda _, t=self.table_carburant, r="carburants":
            self.on_modifier_generique(t, r)
        )
        btn_sup_carburants = QPushButton("🗑️ Supprimer")
        btn_sup_carburants.clicked.connect(
            lambda _, t=self.table_carburant, r="carburants":
            self.on_supprimer_generique(t, r)
        )
        boutons_carburants.addWidget(btn_mod_carburants)
        boutons_carburants.addWidget(btn_sup_carburants)
        layout.addLayout(boutons_carburants)

        layout.addWidget(self.table_carburant)

        self.label_total_carburant = QLabel(
            "<h3>Total Montant Total payé : 0 KMF</h3>"
        )
        layout.addWidget(self.label_total_carburant)

        boutons_export = QHBoxLayout()
        boutons_export.addStretch()
        btn_pdf_carburants = QPushButton(
            "Exporter en PDF"
        )
        btn_pdf_carburants.clicked.connect(
            self._exporter_carburants_pdf
        )
        boutons_export.addWidget(btn_pdf_carburants)
        layout.addLayout(boutons_export)

        return widget

    def load_carburants(self):
        self.table_carburant.setRowCount(0)
        self._carburants_data = []
        if not self.bus_courant:
            self._maj_total_carburant()
            return
        try:
            data = self.api_client.request(
                "GET",
                "/api/transport/carburants",
                params={"bus_id": self.bus_courant.get("id")},
                authenticated=True,
            )
            if isinstance(data, list):
                self._carburants_data = data
                immats = sorted({
                    self._immatriculation_ligne(x)
                    for x in data
                })
                self._remplir_combo_etat_bus(immats)
                self._filtrer_carburants()
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible de charger le carburant.\n\n"
                + str(error)
            )

    def _remplir_combo_etat_bus(self, immats):
        combo = getattr(
            self, "combo_etat_bus_carburant", None
        )
        if combo is None:
            return
        courant = combo.currentText()
        combo.blockSignals(True)
        combo.clear()
        combo.addItem("Tous")
        for imm in immats:
            if imm:
                combo.addItem(imm)
        if courant and combo.findText(courant) >= 0:
            combo.setCurrentText(courant)
        combo.blockSignals(False)

    def _reinitialiser_periode_carburant(self):
        chk = getattr(
            self, "chk_periode_carburant", None
        )
        if chk is not None:
            chk.setChecked(False)
        self._filtrer_carburants()

    def _immatriculation_ligne(self, x):
        return str(
            x.get("immatriculation")
            or (self.bus_courant or {}).get(
                "immatriculation", ""
            )
        )

    def _filtrer_carburants(self):
        table = self.table_carburant
        table.setRowCount(0)
        filtre = "Tous"
        combo = getattr(
            self, "combo_etat_bus_carburant", None
        )
        if combo is not None:
            filtre = combo.currentText() or "Tous"
        periode_active = getattr(
            self, "chk_periode_carburant", None
        )
        filtre_periode = bool(
            periode_active and periode_active.isChecked()
        )
        date_debut = ""
        date_fin = ""
        if filtre_periode:
            date_debut = (
                self.date_debut_carburant.date()
                .toString("yyyy-MM-dd")
            )
            date_fin = (
                self.date_fin_carburant.date()
                .toString("yyyy-MM-dd")
            )
        for x in getattr(self, "_carburants_data", []):
            imm = self._immatriculation_ligne(x)
            if filtre != "Tous" and imm != filtre:
                continue
            if filtre_periode:
                ligne_date = str(
                    x.get("derniere_recharge") or ""
                )[:10]
                if not (
                    date_debut <= ligne_date <= date_fin
                ):
                    continue
            row = table.rowCount()
            table.insertRow(row)

            def fmt_montant(v):
                return (
                    f"{int(v):,} KMF".replace(",", " ")
                    if v else ""
                )

            def fmt_date(d):
                txt = str(d or "")[:10]
                if txt:
                    try:
                        an, mois, jour = txt.split("-")
                        return f"{jour}/{mois}/{an}"
                    except Exception:
                        return txt
                return ""

            valeurs = [
                str(x.get("volume_litres") or ""),
                fmt_montant(x.get("frais_carburant")),
                str(x.get("kilometrage") or ""),
                fmt_date(x.get("derniere_recharge")),
                fmt_montant(x.get("montant_carburant")),
                imm,
            ]
            for col, val in enumerate(valeurs):
                item = QTableWidgetItem(val)
                item.setTextAlignment(
                    Qt.AlignCenter | Qt.AlignVCenter
                )
                if col == 0:
                    item.setData(Qt.UserRole, x)
                table.setItem(row, col, item)
        self._maj_total_carburant()

    def _maj_total_carburant(self):
        total = 0
        table = self.table_carburant
        for r in range(table.rowCount()):
            item = table.item(r, 4)
            if item is None:
                continue
            txt = (
                item.text()
                .replace("KMF", "")
                .replace(" ", "")
            )
            try:
                total += int(txt)
            except Exception:
                pass
        label = getattr(self, "label_total_carburant", None)
        if label is not None:
            label.setText(
                "<h3>Total Montant Total payé : "
                f"{total:,} KMF</h3>".replace(",", " ")
            )

    def _exporter_carburants_pdf(self):
        table = self.table_carburant
        if table.rowCount() == 0:
            QMessageBox.information(
                self, "Export PDF",
                "Aucune ligne ? exporter."
            )
            return
        filtre = "Tous"
        combo = getattr(
            self, "combo_etat_bus_carburant", None
        )
        if combo is not None:
            filtre = combo.currentText() or "Tous"
        lignes_html = ""
        for r in range(table.rowCount()):
            cellules = ""
            for col in range(table.columnCount()):
                item = table.item(r, col)
                cellules += (
                    f"<td>{item.text() if item else ''}</td>"
                )
            lignes_html += f"<tr>{cellules}</tr>"
        entetes = ""
        for col in range(table.columnCount()):
            entetes += (
                "<th>"
                + table.horizontalHeaderItem(col).text()
                + "</th>"
            )
        html = f"""
        <h2>Etat Carburant du Bus</h2>
        <p>Filtre Etat de Bus : {filtre}</p>
        <table border="1" cellspacing="0" cellpadding="4">
        <tr>{entetes}</tr>
        {lignes_html}
        </table>
        """
        try:
            from PySide6.QtPrintSupport import QPrinter
            from PySide6.QtGui import QTextDocument
            from PySide6.QtWidgets import QFileDialog
            printer = QPrinter(QPrinter.HighResolution)
            printer.setOutputFormat(QPrinter.PdfFormat)
            nom = (
                "etat_carburant_"
                + filtre.replace(" ", "_")
                + ".pdf"
            )
            chemin, _ = QFileDialog.getSaveFileName(
                self, "Enregistrer le PDF", nom,
                "Fichiers PDF (*.pdf)"
            )
            if not chemin:
                return
            if not chemin.lower().endswith(".pdf"):
                chemin += ".pdf"
            printer.setOutputFileName(chemin)
            doc = QTextDocument()
            doc.setHtml(html)
            doc.print_(printer)
            QMessageBox.information(
                self, "Export PDF",
                "PDF exporte avec succes :\n" + chemin
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible d'exporter en PDF.\n\n"
                + str(error)
            )

    def _calculer_montant_carburant(self):
        def chiffres(txt):
            return "".join(ch for ch in txt if ch.isdigit())

        volume_txt = chiffres(self.input_volume.text())
        prix_txt = chiffres(self.input_frais_carburant.text())
        volume = float(volume_txt) if volume_txt else 0
        prix = float(prix_txt) if prix_txt else 0
        total = volume * prix
        self.input_montant_carburant.setText(
            f"{int(total)}" if total else ""
        )

    def on_enregistrer_carburant(self):
        if not self.bus_courant:
            QMessageBox.warning(
                self, "Sélection requise",
                "Veuillez d'abord sélectionner un bus dans "
                "'Gestion des Bus'."
            )
            return

        def chiffres(txt):
            return "".join(ch for ch in txt if ch.isdigit())

        volume = chiffres(self.input_volume.text())
        frais = chiffres(self.input_frais_carburant.text())
        montant = chiffres(self.input_montant_carburant.text())

        payload = {
            "bus_id": self.bus_courant.get("id"),
            "volume_litres": float(volume) if volume else None,
            "kilometrage": (
                float(chiffres(self.input_kilometrage.text()))
                if chiffres(self.input_kilometrage.text())
                else None
            ),
            "frais_carburant": float(frais) if frais else None,
            "derniere_recharge": (
                self.date_recharge.date().toString("yyyy-MM-dd")
            ),
            "montant_carburant": (
                float(montant) if montant else None
            ),
        }

        try:
            if getattr(self, "editing_carburant", None):
                self.api_client.request(
                    "PUT",
                    f"/api/transport/carburants/{self.editing_carburant}",
                    json=payload,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "POST",
                    "/api/transport/carburants",
                    json=payload,
                    authenticated=True,
                )
            self.editing_carburant = None
            QMessageBox.information(
                self, "Succès", "Recharge enregistrée avec succès."
            )
            self.input_volume.clear()
            self.input_kilometrage.clear()
            self.input_frais_carburant.clear()
            self.input_montant_carburant.clear()
            self.load_carburants()
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    # ---------------- ONGLET MECANIQUE ----------------

    def _creer_onglet_mecanique(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)

        layout.addWidget(QLabel("<h3>Etat Mécanique</h3>"))

        form = QFormLayout()
        self.label_immat_mecanique = QLabel("—")
        form.addRow("N° d'Immatriculation :", self.label_immat_mecanique)

        self.input_panne = QLineEdit()
        self.input_panne.setPlaceholderText(
            "Dcrire la panne signalée"
        )
        form.addRow(
            "Signalisation d'une panne :", self.input_panne
        )

        self.input_frais_mecanicien = QLineEdit()
        self.input_frais_mecanicien.setPlaceholderText(
            "Exemple : 50000 (KMF)"
        )
        form.addRow(
            "Frais Mécanicien ou garage (KMF) :",
            self.input_frais_mecanicien,
        )

        self.date_intervention = QDateEdit()
        self.date_intervention.setCalendarPopup(True)
        self.date_intervention.setDisplayFormat("dd/MM/yyyy")
        form.addRow(
            "Date d'intervention mcanique :",
            self.date_intervention,
        )

        self.input_achat_piece = QLineEdit()
        self.input_achat_piece.setPlaceholderText(
            "Exemple : Plaquettes de frein"
        )
        form.addRow(
            "Nom de la Pièce achetée :", self.input_achat_piece
        )

        self.combo_quantite = QComboBox()
        for i in range(1, 21):
            self.combo_quantite.addItem(str(i), i)
        form.addRow("Quantité du pièce :", self.combo_quantite)

        self.input_prix_unitaire = QLineEdit()
        self.input_prix_unitaire.setPlaceholderText(
            "Exemple : 25000 (KMF)"
        )
        form.addRow("Prix Unitaire (KMF) :", self.input_prix_unitaire)

        self.label_total_pieces = QLabel("0 KMF")
        form.addRow(
            "Montant Total des Pièces :", self.label_total_pieces
        )

        layout.addLayout(form)

        boutons = QHBoxLayout()
        boutons.addStretch()
        btn = QPushButton("💾 Enregistrer")
        btn.clicked.connect(self.on_enregistrer_mecanique)
        boutons.addWidget(btn)
        layout.addLayout(boutons)

        filtre_date = QHBoxLayout()
        self.chk_filtre_date_mecanique = QCheckBox(
            "Filtrer par date"
        )
        self.chk_filtre_date_mecanique.toggled.connect(
            lambda _: self._filtrer_mecaniques()
        )
        filtre_date.addWidget(
            self.chk_filtre_date_mecanique
        )
        self.filtre_date_mecanique = QDateEdit()
        self.filtre_date_mecanique.setCalendarPopup(True)
        self.filtre_date_mecanique.setDisplayFormat(
            "dd/MM/yyyy"
        )
        self.filtre_date_mecanique.dateChanged.connect(
            lambda _: self._filtrer_mecaniques()
        )
        filtre_date.addWidget(
            self.filtre_date_mecanique
        )
        btn_reset_date = QPushButton("Reinitialiser")
        btn_reset_date.clicked.connect(
            self._reinitialiser_filtre_mecanique
        )
        filtre_date.addWidget(btn_reset_date)
        filtre_date.addStretch()
        layout.addLayout(filtre_date)

        layout.addWidget(QLabel("<b>Table Transport</b>"))
        self.table_mecanique = QTableWidget()
        self.table_mecanique.setColumnCount(9)
        self.table_mecanique.setHorizontalHeaderLabels(
            [
                "Panne",
                "Frais Mécanicien",
                "Date Intervention",
                "Nom de la Pièce",
                "Quantité",
                "Prix Unitaire",
                "Montant Total des Pièces",
                "Total payé",
                "Immatriculation",
            ]
        )
        self.table_mecanique.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_mecanique.setEditTriggers(
            QTableWidget.NoEditTriggers
        )
        boutons_mecaniques = QHBoxLayout()
        boutons_mecaniques.addStretch()
        btn_mod_mecaniques = QPushButton("✏️ Modifier")
        btn_mod_mecaniques.clicked.connect(
            lambda _, t=self.table_mecanique, r="mecaniques":
            self.on_modifier_generique(t, r)
        )
        btn_sup_mecaniques = QPushButton("🗑️ Supprimer")
        btn_sup_mecaniques.clicked.connect(
            lambda _, t=self.table_mecanique, r="mecaniques":
            self.on_supprimer_generique(t, r)
        )
        boutons_mecaniques.addWidget(btn_mod_mecaniques)
        boutons_mecaniques.addWidget(btn_sup_mecaniques)
        layout.addLayout(boutons_mecaniques)

        layout.addWidget(self.table_mecanique)

        self.label_total_mecanique = QLabel(
            "<h3>Total pay\u00e9 : 0 KMF</h3>"
        )
        layout.addWidget(self.label_total_mecanique)

        # Calcul automatique du total des pieces
        self.combo_quantite.currentIndexChanged.connect(
            self._calculer_total_pieces
        )
        self.input_prix_unitaire.textChanged.connect(
            self._calculer_total_pieces
        )

        return widget

    def _calculer_total_pieces(self):
        quantite = self.combo_quantite.currentData() or 0
        prix_txt = "".join(
            ch for ch in self.input_prix_unitaire.text() if ch.isdigit()
        )
        prix = int(prix_txt) if prix_txt else 0
        total = quantite * prix
        self.label_total_pieces.setText(
            f"{total:,} KMF".replace(",", " ")
        )

    def load_mecaniques(self):
        self.table_mecanique.setRowCount(0)
        self._mecaniques_data = []
        if not self.bus_courant:
            self._maj_total_mecanique()
            return
        try:
            data = self.api_client.request(
                "GET",
                "/api/transport/mecaniques",
                params={"bus_id": self.bus_courant.get("id")},
                authenticated=True,
            )
            if isinstance(data, list):
                self._mecaniques_data = data
                self._filtrer_mecaniques()
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible de charger la mecanique.\n\n"
                + str(error)
            )

    def _filtrer_mecaniques(self):
        table = self.table_mecanique
        table.setRowCount(0)
        actif = getattr(
            self, "chk_filtre_date_mecanique", None
        )
        filtre_actif = bool(actif and actif.isChecked())
        date_sel = ""
        if filtre_actif:
            date_sel = (
                self.filtre_date_mecanique.date()
                .toString("yyyy-MM-dd")
            )
        for x in getattr(self, "_mecaniques_data", []):
            if filtre_actif:
                ligne_date = str(
                    x.get("date_intervention") or ""
                )[:10]
                if ligne_date != date_sel:
                    continue
            row = table.rowCount()
            table.insertRow(row)

            def fmt_montant(v):
                return (
                    f"{int(v):,} KMF".replace(",", " ")
                    if v else ""
                )

            def fmt_date(d):
                txt = str(d or "")[:10]
                if txt:
                    try:
                        an, mois, jour = txt.split("-")
                        return f"{jour}/{mois}/{an}"
                    except Exception:
                        return txt
                return ""

            valeurs = [
                x.get("signalisation_panne") or "",
                fmt_montant(x.get("frais_mecanicien")),
                fmt_date(x.get("date_intervention")),
                x.get("achat_piece") or "",
                str(x.get("quantite_piece") or ""),
                fmt_montant(x.get("prix_unitaire")),
                fmt_montant(
                    (x.get("quantite_piece") or 0)
                    * (x.get("prix_unitaire") or 0)
                ),
                fmt_montant(
                    (x.get("frais_mecanicien") or 0)
                    + (x.get("quantite_piece") or 0)
                    * (x.get("prix_unitaire") or 0)
                ),
                (self.bus_courant or {}).get(
                    "immatriculation", ""
                ),
            ]
            for col, val in enumerate(valeurs):
                item = QTableWidgetItem(val)
                item.setTextAlignment(
                    Qt.AlignCenter | Qt.AlignVCenter
                )
                if col == 0 and val:
                    item.setForeground(
                        QBrush(QColor("#CC0000"))
                    )
                    police = QFont()
                    police.setBold(True)
                    item.setFont(police)
                if col == 0:
                    item.setData(Qt.UserRole, x)
                table.setItem(row, col, item)
        self._maj_total_mecanique()

    def _maj_total_mecanique(self):
        total = 0
        table = self.table_mecanique
        for r in range(table.rowCount()):
            item = table.item(r, 7)
            if item is None:
                continue
            txt = (
                item.text()
                .replace("KMF", "")
                .replace(" ", "")
            )
            try:
                total += int(txt)
            except Exception:
                pass
        label = getattr(
            self, "label_total_mecanique", None
        )
        if label is not None:
            label.setText(
                "<h3>Total pay\u00e9 : "
                f"{total:,} KMF</h3>".replace(",", " ")
            )

    def _reinitialiser_filtre_mecanique(self):
        chk = getattr(
            self, "chk_filtre_date_mecanique", None
        )
        if chk is not None:
            chk.setChecked(False)
        self._filtrer_mecaniques()

    def _maj_total_bus(self):
        total = 0
        table = self.table_bus
        for r in range(table.rowCount()):
            for col in (3, 7):
                item = table.item(r, col)
                if item is None:
                    continue
                txt = (
                    item.text()
                    .replace("KMF", "")
                    .replace(" ", "")
                )
                try:
                    total += int(txt)
                except Exception:
                    pass
        label = getattr(self, "label_total_bus", None)
        if label is not None:
            label.setText(
                "<h3>Total Frais Assurance + Frais Visite : "
                f"{total:,} KMF</h3>".replace(",", " ")
            )

    def on_enregistrer_mecanique(self):
        if not self.bus_courant:
            QMessageBox.warning(
                self, "Sélection requise",
                "Veuillez d'abord sélectionner un bus dans "
                "'Gestion des Bus'."
            )
            return

        def chiffres(txt):
            return "".join(ch for ch in txt if ch.isdigit())

        mecanicien = chiffres(self.input_frais_mecanicien.text())
        prix = chiffres(self.input_prix_unitaire.text())
        quantite = self.combo_quantite.currentData() or 0

        payload = {
            "bus_id": self.bus_courant.get("id"),
            "signalisation_panne": (
                self.input_panne.text().strip() or None
            ),
            "frais_mecanicien": (
                float(mecanicien) if mecanicien else None
            ),
            "date_intervention": (
                self.date_intervention.date().toString("yyyy-MM-dd")
            ),
            "achat_piece": (
                self.input_achat_piece.text().strip() or None
            ),
            "quantite_piece": quantite,
            "prix_unitaire": float(prix) if prix else None,
            "montant_total_pieces": float(quantite * prix),
        }

        try:
            if getattr(self, "editing_mecanique", None):
                self.api_client.request(
                    "PUT",
                    f"/api/transport/mecaniques/{self.editing_mecanique}",
                    json=payload,
                    authenticated=True,
                )
            else:
                self.api_client.request(
                    "POST",
                    "/api/transport/mecaniques",
                    json=payload,
                    authenticated=True,
                )
            self.editing_mecanique = None
            QMessageBox.information(
                self, "Succès", "Intervention enregistrée avec succès."
            )
            self.input_panne.clear()
            self.input_frais_mecanicien.clear()
            self.input_achat_piece.clear()
            self.input_prix_unitaire.clear()
            self.load_mecaniques()
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    # ---------------- GESTION DES ONGLETS BUS ----------------

    def _index_onglet(self, titre):
        for i in range(self.tabs.count()):
            if self.tabs.tabText(i).strip().lower() == titre.lower():
                return i
        return -1

    def _desactiver_onglets_bus(self):
        for titre in ("Etat Carburant du Bus", "Etat Mécanique"):
            idx = self._index_onglet(titre)
            if idx >= 0:
                self.tabs.setTabEnabled(idx, False)

    def _activer_onglets_bus_tabs(self):
        for titre in ("Etat Carburant du Bus", "Etat Mécanique"):
            idx = self._index_onglet(titre)
            if idx >= 0:
                self.tabs.setTabEnabled(idx, True)

    def _activer_onglets_bus(self, bus):
        self.bus_courant = bus
        immatriculation = bus.get("immatriculation", "—")
        if hasattr(self, "label_immat_carburant"):
            self.label_immat_carburant.setText(immatriculation)
        if hasattr(self, "label_immat_mecanique"):
            self.label_immat_mecanique.setText(immatriculation)
        self._activer_onglets_bus_tabs()
        if hasattr(self, "load_carburants"):
            self.load_carburants()
        if hasattr(self, "load_mecaniques"):
            self.load_mecaniques()

    def on_bus_selection_changed(self):
        ligne = self.table_bus.currentRow()
        if ligne < 0:
            return
        item = self.table_bus.item(ligne, 0)
        bus = item.data(Qt.UserRole) if item else None
        if bus:
            self._activer_onglets_bus(bus)

# ---------------- MODIFIER / SUPPRIMER ----------------

    def _table_selection(self, table):
        row = table.currentRow()
        if row < 0:
            return None
        item = table.item(row, 0)
        return item.data(Qt.UserRole) if item else None

    def _reload_table(self, ressource):
        loaders = {
            "abonnements": "load_abonnements",
            "paiements": "load_paiements",
            "buses": "load_buses",
            "carburants": "load_carburants",
            "mecaniques": "load_mecaniques",
        }
        loader = getattr(self, loaders.get(ressource, ""), None)
        if loader:
            loader()

    def on_supprimer_generique(self, table, ressource):
        data = self._table_selection(table)
        if not isinstance(data, dict) or "id" not in data:
            QMessageBox.warning(
                self, "Sélection",
                "Veuillez sélectionner une ligne."
            )
            return
        reponse = QMessageBox.question(
            self, "Confirmation",
            "Voulez-vous vraiment supprimer cette ligne ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return
        try:
            self.api_client.request(
                "DELETE",
                f"/api/transport/{ressource}/{data['id']}",
                authenticated=True,
            )
            self._reload_table(ressource)
            QMessageBox.information(
                self, "Succès", "Ligne supprimée."
            )
        except Exception as error:
            QMessageBox.critical(self, "Erreur", str(error))

    def _set_date(self, widget, valeur):
        if widget and valeur:
            try:
                from PySide6.QtCore import QDate
                widget.setDate(
                    QDate.fromString(str(valeur)[:10], "yyyy-MM-dd")
                )
            except Exception:
                pass

    def on_modifier_generique(self, table, ressource):
        data = self._table_selection(table)
        if not isinstance(data, dict):
            QMessageBox.warning(
                self, "Sélection",
                "Veuillez sélectionner une ligne."
            )
            return

        if ressource == "buses":
            self.editing_bus = data.get("id")
            self.input_immatriculation.setText(
                data.get("immatriculation") or ""
            )
            self.input_chauffeur.setText(data.get("chauffeur") or "")
            self.input_tel_chauffeur.setText(
                data.get("telephone") or ""
            )
            self._set_date(
                self.date_edition_assurance,
                data.get("date_edition_assurance"),
            )
            self._set_date(
                self.date_expiration_assurance,
                data.get("date_expiration_assurance"),
            )
            self._set_date(
                self.date_edition_visite,
                data.get("date_edition_visite"),
            )
            self.input_frais_assurance.setText(
                str(data.get("frais_assurance") or "")
            )
            self._set_date(
                self.date_operation_assurance,
                data.get("date_operation_assurance"),
            )
            self.input_frais_visite.setText(
                str(data.get("frais_visite") or "")
            )
            self._set_date(
                self.date_operation_visite,
                data.get("date_operation_visite"),
            )
            self._set_date(
                self.date_expiration_visite,
                data.get("date_expiration_visite"),
            )

        elif ressource == "abonnements":
            self.editing_abonnement = data.get("id")

            # Matricule
            self.input_matricule.setText(
                data.get("matricule") or ""
            )

            # Bus affecte
            if hasattr(self, "combo_bus_abonnement"):
                bus_idx = (
                    self.combo_bus_abonnement.findData(
                        data.get("bus_affecte")
                    )
                )
                if bus_idx >= 0:
                    self.combo_bus_abonnement.setCurrentIndex(bus_idx)
                else:
                    self.combo_bus_abonnement.setCurrentIndex(0)

            # Nom et Prenom de l'eleve
            self.input_eleve.setText(
                data.get("eleve_nom_prenom") or ""
            )

            # Lieu de residence
            self.input_lieu.setText(
                data.get("eleve_lieu")
                or data.get("lieu_residence")
                or ""
            )

            # Telephone des parents
            self.input_telephone.setText(
                data.get("eleve_telephone")
                or data.get("telephone_parents")
                or ""
            )

            # Frais de transport
            frais = data.get("frais_transport")
            self.input_frais.setText(
                str(int(frais)) if frais else ""
            )

            # Combos : selection par identifiant
            def choisir_par_id(combo, identifiant):
                if identifiant is None or combo is None:
                    return
                idx = combo.findData(identifiant)
                if idx >= 0:
                    combo.setCurrentIndex(idx)

            choisir_par_id(self.combo_classe, data.get("classe_id"))
            choisir_par_id(
                self.combo_annee, data.get("school_year_id")
            )

            # Date de paiement si le champ existe
            widget_date = getattr(self, "date_paiement", None)
            if widget_date is not None:
                self._set_date(
                    widget_date, data.get("date_paiement")
                )

        elif ressource == "carburants":
            self.editing_carburant = data.get("id")
            self.input_volume.setText(
                str(data.get("volume_litres") or "")
            )
            self.input_frais_carburant.setText(
                str(data.get("frais_carburant") or "")
            )
            self.input_kilometrage.setText(
                str(data.get("kilometrage") or "")
            )
            self.input_montant_carburant.setText(
                str(data.get("montant_carburant") or "")
            )
            self._set_date(
                self.date_recharge, data.get("derniere_recharge")
            )
            self._calculer_montant_carburant()

        elif ressource == "mecaniques":
            self.editing_mecanique = data.get("id")
            self.input_panne.setText(
                data.get("signalisation_panne") or ""
            )
            self.input_frais_mecanicien.setText(
                str(data.get("frais_mecanicien") or "")
            )
            self.input_achat_piece.setText(
                data.get("achat_piece") or ""
            )
            self.input_prix_unitaire.setText(
                str(data.get("prix_unitaire") or "")
            )
            quantite = data.get("quantite_piece") or 1
            index = self.combo_quantite.findData(quantite)
            if index >= 0:
                self.combo_quantite.setCurrentIndex(index)
            self._set_date(
                self.date_intervention,
                data.get("date_intervention"),
            )

        else:
            # Abonnements / Paiements : pre-remplissage generique
            for cle, valeur in data.items():
                for prefix in ("input_", "combo_", "date_"):
                    widget = getattr(self, prefix + cle, None)
                    if widget is None:
                        continue
                    if hasattr(widget, "setText"):
                        widget.setText(str(valeur or ""))
                    elif hasattr(widget, "setDate"):
                        self._set_date(widget, valeur)




