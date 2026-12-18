import unicodedata
import csv
# -*- coding: utf-8 -*-
import html

from PySide6.QtCore import Signal, Qt, QDate, QMarginsF
from PySide6.QtGui import QFont, QColor, QPageLayout, QPageSize, QTextDocument
from PySide6.QtPrintSupport import QPrinter, QPrintDialog
from PySide6.QtWidgets import QFileDialog, QCheckBox
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
    QPushButton, QFormLayout, QLineEdit, QComboBox, QSpinBox,
    QDoubleSpinBox, QTableWidget, QTableWidgetItem, QHeaderView,
    QTextEdit, QMessageBox, QDialog, QDateEdit, QGroupBox,
    QDialogButtonBox,
)

MOIS = [
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
    "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
]

LIBELLES = [
    "Matricule", "Nom", "Prénom", "N° de compte", "Fonction", "Tél.",
    "Salaire de Base",
    "Indemnité", "Prime", "Salaire Brut", "Avances et Acompte",
    "Cotisation IDV", "Cotisation patronale", "IGR", "Salaire Net",
]


class PayrollView(QWidget):
    back_requested = Signal()

    def __init__(self, api_client=None, parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.salaires = []
        self._dates_enregistrement = {}
        self._dates_paiement = {}
        self._dates_lignes = []

        layout = QVBoxLayout(self)

        header = QHBoxLayout()
        self.btn_back = QPushButton("← Retour")
        self.btn_back.clicked.connect(self.back_requested.emit)
        titre = QLabel("ETAT SALARIAL")
        titre.setFont(QFont("Arial", 18, QFont.Bold))
        titre.setStyleSheet("color: #2c3e50;")
        header.addWidget(self.btn_back)
        header.addStretch()
        header.addWidget(titre)
        header.addStretch()
        layout.addLayout(header)

        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self._creer_onglet_salaires()
        self._creer_onglet_bulletin()

        self.charger_employes()
        self._charger_payroll()
        self._trier_par_matricule()

    # ---------------- Onglet Edition de Salaire ----------------
    def _creer_onglet_salaires(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        bouton_haut = QHBoxLayout()
        btn_ajouter = QPushButton("+ Ajouter")
        btn_ajouter.clicked.connect(self.ouvrir_formulaire_ajout)
        bouton_haut.addWidget(btn_ajouter)
        bouton_haut.addStretch()
        layout.addLayout(bouton_haut)

        barre_recherche = QHBoxLayout()
        barre_recherche.addWidget(QLabel("Recherche :"))
        self.recherche_salaires = QLineEdit()
        self.recherche_salaires.setPlaceholderText(
            "Rechercher (matricule, nom, prenom, fonction...)"
        )
        self.recherche_salaires.textChanged.connect(
            self._filtrer_tableau
        )
        barre_recherche.addWidget(self.recherche_salaires, 1)
        self.btn_export_pdf = QPushButton("Exporter en PDF")
        self.btn_export_pdf.clicked.connect(self._exporter_pdf)
        self.btn_export_excel = QPushButton("Exporter en Excel")
        self.btn_import_excel = QPushButton("Importer un fichier Excel")
        self.btn_import_excel.clicked.connect(self._importer_excel)
        self.btn_export_excel.clicked.connect(self._exporter_excel)
        barre_recherche.addWidget(self.btn_export_pdf)
        barre_recherche.addWidget(self.btn_export_excel)
        barre_recherche.addWidget(self.btn_import_excel)
        layout.addLayout(barre_recherche)


        self.table_salaires = QTableWidget()
        self.table_salaires.setColumnCount(len(LIBELLES))
        self.table_salaires.setHorizontalHeaderLabels(LIBELLES)
        self.table_salaires.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_salaires.setSelectionBehavior(
            QTableWidget.SelectionBehavior.SelectRows
        )
        barre_total = QHBoxLayout()
        barre_total.addWidget(
            QLabel("Date de paiement du total :")
        )
        self.date_paiement_total = QDateEdit()
        self.date_paiement_total.setCalendarPopup(True)
        self.date_paiement_total.setDisplayFormat("dd/MM/yyyy")
        self.date_paiement_total.setDate(QDate.currentDate())
        barre_total.addWidget(self.date_paiement_total)
        self.btn_total_paie = QPushButton(
            "Enregistrer le Total Salaire Net"
        )
        self.btn_total_paie.clicked.connect(
            self._enregistrer_total_salaire
        )
        barre_total.addWidget(self.btn_total_paie)
        self.btn_vider_table = QPushButton("Vider la table")
        self.btn_vider_table.clicked.connect(self._vider_table_etat_salarial)
        barre_total.addWidget(self.btn_vider_table)
        from PySide6.QtWidgets import QComboBox
        etiquette_mois = QLabel(
            "Paiement du Mois de :"
        )
        barre_total.addWidget(etiquette_mois)
        self.combo_mois_paiement = QComboBox()
        self.combo_mois_paiement.addItems([
            "Septembre",
            "Octobre",
            "Novembre",
            "D\u00e9cembre",
            "Janvier",
            "F\u00e9vrier",
            "Mars",
            "Avril",
            "Mai",
            "Juin",
        ])
        barre_total.addWidget(
            self.combo_mois_paiement
        )
        btn_excel_etat = QPushButton(
            "Exporter Etat de Salaire en Excel"
        )
        btn_excel_etat.clicked.connect(
            self._exporter_etat_salaire_excel
        )
        barre_total.addWidget(btn_excel_etat)
        btn_pdf_etat = QPushButton(
            "Exporter Etat de Salaire en PDF"
        )
        btn_pdf_etat.clicked.connect(
            self._exporter_etat_salaire_pdf
        )
        barre_total.addWidget(btn_pdf_etat)
        barre_total.addStretch()
        layout.addLayout(barre_total)

        layout.addWidget(self.table_salaires)
        self.table_salaires.itemSelectionChanged.connect(
            self._on_selection_paie
        )

        boutons_bas = QHBoxLayout()
        btn_modifier = QPushButton("Modifier")
        btn_modifier.clicked.connect(self.modifier_salaire)
        btn_supprimer = QPushButton("Supprimer")
        btn_supprimer.clicked.connect(self.supprimer_salaire)
        boutons_bas.addWidget(btn_modifier)
        boutons_bas.addWidget(btn_supprimer)
        boutons_bas.addStretch()
        layout.addLayout(boutons_bas)

        self.tabs.addTab(page, "Edition de Salaire")

    # ---------------- Formulaire (fenetre modale) ----------------
    def ouvrir_formulaire_ajout(self):
        self._ouvrir_formulaire(None)

    def modifier_salaire(self):
        row = self.table_salaires.currentRow()
        if row < 0:
            QMessageBox.warning(
                self, "Sélection requise",
                "Veuillez sélectionner un salaire dans la table."
            )
            return
        self._ouvrir_formulaire(row)

    def _ouvrir_formulaire(self, row):
        if row is not None:
            item = self.table_salaires.item(row, 0)
            if item and item.text() == "Total":
                QMessageBox.warning(
                    self, "Action non autorisee",
                    "La ligne Total ne peut pas etre modifiee."
                )
                return
        dialog = QDialog(self)
        dialog.setWindowTitle(
            "Ajouter un salaire" if row is None else "Modifier le salaire"
        )
        dialog.setMinimumWidth(560)

        layout = QVBoxLayout(dialog)
        form = QFormLayout()

        matricule = QLineEdit()
        nom = QLineEdit()
        prenom = QLineEdit()
        numero_compte = QLineEdit()
        telephone = QLineEdit()
        adresse = QLineEdit()
        email = QLineEdit()
        fonction = QLineEdit()
        date_paiement = QDateEdit()
        date_paiement.setCalendarPopup(True)
        date_paiement.setDisplayFormat("dd/MM/yyyy")
        date_paiement.setDate(QDate.currentDate())

        salaire_base = QDoubleSpinBox()
        salaire_base.setRange(0, 1000000000)
        indemnite = QDoubleSpinBox()
        indemnite.setRange(0, 1000000000)
        prime = QDoubleSpinBox()
        prime.setRange(0, 1000000000)
        avances = QDoubleSpinBox()
        avances.setRange(0, 1000000000)
        cotisation_idv = QDoubleSpinBox()
        cotisation_idv.setRange(0, 1000000000)
        cotisation_patronale = QDoubleSpinBox()
        cotisation_patronale.setRange(0, 1000000000)
        igr = QDoubleSpinBox()
        igr.setRange(0, 1000000000)

        salaire_brut = QLineEdit()
        salaire_brut.setReadOnly(True)
        salaire_net = QLineEdit()
        salaire_net.setReadOnly(True)

        form.addRow("Matricule :", matricule)
        form.addRow("Nom :", nom)
        form.addRow("Prénom :", prenom)
        form.addRow("N° de compte :", numero_compte)
        form.addRow("N° Tél. :", telephone)
        form.addRow("Adresse :", adresse)
        form.addRow("Adresse E-mail :", email)
        form.addRow("Fonction :", fonction)
        form.addRow("Date de recrutement :", date_paiement)
        form.addRow("Salaire de Base (KMF) :", salaire_base)
        form.addRow("Indemnité (KMF) :", indemnite)
        form.addRow("Prime (KMF) :", prime)
        form.addRow("Salaire Brut (KMF) :", salaire_brut)
        form.addRow("Avances et Acompte (KMF) :", avances)
        form.addRow("Cotisation IDV de la retraite (KMF) :", cotisation_idv)
        form.addRow("Cotisation patronale de la retraite (KMF) :", cotisation_patronale)
        form.addRow("IGR (KMF) :", igr)
        form.addRow("Salaire Net (KMF) :", salaire_net)

        def calculer():
            brut = salaire_base.value() + indemnite.value() + prime.value()
            salaire_brut.setText(f"{brut:g}")
            net = (
                brut - avances.value() - cotisation_idv.value()
                - cotisation_patronale.value() - igr.value()
            )
            salaire_net.setText(f"{net:.2f}")

        for champ in (
            salaire_base, indemnite, prime, avances,
            cotisation_idv, cotisation_patronale, igr,
        ):
            champ.valueChanged.connect(calculer)

        if row is not None:
            valeurs = [
                self.table_salaires.item(row, col).text()
                for col in range(len(LIBELLES))
            ]
            matricule.setText(valeurs[0])
            nom.setText(valeurs[1])
            prenom.setText(valeurs[2])
            numero_compte.setText(valeurs[3])
            fonction.setText(valeurs[4])
            telephone.setText(valeurs[5])
            salaire_base.setValue(float(valeurs[6] or 0))
            indemnite.setValue(float(valeurs[7] or 0))
            prime.setValue(float(valeurs[8] or 0))
            avances.setValue(float(valeurs[10] or 0))
            cotisation_idv.setValue(float(valeurs[11] or 0))
            cotisation_patronale.setValue(float(valeurs[12] or 0))
            igr.setValue(float(valeurs[13] or 0))
            calculer()

        layout.addLayout(form)

        boutons = QHBoxLayout()
        btn_enregistrer = QPushButton("Enregistrer")
        btn_annuler = QPushButton("Annuler")
        btn_enregistrer.clicked.connect(dialog.accept)
        btn_annuler.clicked.connect(dialog.reject)
        boutons.addWidget(btn_enregistrer)
        boutons.addWidget(btn_annuler)
        layout.addLayout(boutons)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        if not matricule.text().strip() or not nom.text().strip():
            QMessageBox.warning(
                self, "Champs requis",
                "Le matricule et le nom sont obligatoires."
            )
            return

        brut = salaire_base.value() + indemnite.value() + prime.value()
        net = (
            brut - avances.value() - cotisation_idv.value()
            - cotisation_patronale.value() - igr.value()
        )

        valeurs = [
            matricule.text().strip(),
            nom.text().strip(),
            prenom.text().strip(),
            numero_compte.text().strip(),
            fonction.text().strip(),
            telephone.text().strip(),
            f"{salaire_base.value():g}",
            f"{indemnite.value():g}",
            f"{prime.value():g}",
            f"{brut:g}",
            f"{avances.value():g}",
            f"{cotisation_idv.value():g}",
            f"{cotisation_patronale.value():g}",
            f"{igr.value():g}",
            f"{net:.2f}",
        ]

        payload = {
            "matricule": valeurs[0],
            "nom": valeurs[1],
            "prenom": valeurs[2],
            "numero_compte": valeurs[3],
            "date_paiement": date_paiement.date().toString("yyyy-MM-dd"),
            "date_recrutement": date_paiement.date().toString("yyyy-MM-dd"),
            "fonction": valeurs[4],
            "telephone": telephone.text().strip(),
            "adresse": adresse.text().strip(),
            "email": email.text().strip(),
            "salaire_base": float(valeurs[6] or 0),
            "indemnite": float(valeurs[7] or 0),
            "prime": float(valeurs[8] or 0),
            "salaire_brut": float(valeurs[9] or 0),
            "avances": float(valeurs[10] or 0),
            "cotisation_idv": float(valeurs[11] or 0),
            "cotisation_patronale": float(valeurs[12] or 0),
            "igr": float(valeurs[13] or 0),
            "salaire_net": float(valeurs[14] or 0),
        }
        try:
            self.api_client.request(
                "POST", "/api/payroll", json=payload, authenticated=True
            )
        except Exception as error:
            QMessageBox.warning(
                self, "Paie",
                "Impossible d enregistrer le salaire.\n\n" + str(error)
            )
            return

        if row is None:
            self._ajouter_ligne_table(valeurs)
        else:
            for col, valeur in enumerate(valeurs):
                item = QTableWidgetItem(valeur)
                item.setTextAlignment(Qt.AlignCenter)
                self.table_salaires.setItem(row, col, item)
        self._mettre_a_jour_total()

    def showEvent(self, event):
        super().showEvent(event)
        if not getattr(self, "_paie_deja_affichee", False):
            self._paie_deja_affichee = True
            return
        self._charger_payroll()

    def charger_enseignants(self):
        try:
            enseignants = self.api_client.request(
                "GET", "/api/teachers", authenticated=True
            ) or []
        except Exception as error:
            QMessageBox.warning(
                self, "Paie",
                "Impossible de charger les enseignants.\n\n" + str(error)
            )
            self._mettre_a_jour_total()
            return

        for t in enseignants:
            salaire_net = float(t.get("salaire_net") or 0)
            valeurs = [
                str(t.get("matricule") or ""),
                str(t.get("nom") or ""),
                str(t.get("prenom") or ""),
                str(t.get("numero_compte") or ""),
                "",
                f"{salaire_net:g}",
                "0",
                "0",
                f"{salaire_net:g}",
                "0",
                "0",
                "0",
                "0",
                f"{salaire_net:g}",
            ]
            payload = {
                "matricule": valeurs[0],
                "nom": valeurs[1],
                "prenom": valeurs[2],
                "numero_compte": valeurs[3],
                "fonction": "",
                "telephone": "",
                "adresse": "",
                "email": "",
                "salaire_base": salaire_net,
                "indemnite": 0,
                "prime": 0,
                "salaire_brut": salaire_net,
                "avances": 0,
                "cotisation_idv": 0,
                "cotisation_patronale": 0,
                "igr": 0,
                "salaire_net": salaire_net,
            }
            try:
                self.api_client.request(
                    "POST", "/api/payroll",
                    json=payload, authenticated=True,
                )
            except Exception as error:
                QMessageBox.warning(
                    self, "Paie",
                    "Impossible d enregistrer l enseignant "
                    + valeurs[0] + " :\n" + str(error)
                )
            self._ajouter_ligne_table(valeurs)
        self._mettre_a_jour_total()

    def _charger_payroll(self):
        try:
            entrees = self.api_client.request(
                "GET", "/api/payroll", authenticated=True
            ) or []
            # Dedupliquer par matricule : garder la derniere fiche de chaque employe
            vus = set()
            entrees_dedup = []
            for e in reversed(entrees):
                mat = str(e.get("matricule") or "")
                if mat and mat not in vus:
                    vus.add(mat)
                    entrees_dedup.append(e)
            entrees = list(reversed(entrees_dedup))
        except Exception as error:
            QMessageBox.warning(
                self, "Paie",
                "Impossible de charger les salaires enregistres.\n\n" + str(error)
            )
            return

        self.table_salaires.setRowCount(0)
        self._dates_lignes = []
        self._dates_paiement = {}
        self._dates_enregistrement = {}
        self._dates_lignes = []

        for e in entrees:
            salaire_base = float(e.get("salaire_base") or 0)
            indemnite = float(e.get("indemnite") or 0)
            prime = float(e.get("prime") or 0)
            brut = float(e.get("salaire_brut") or 0)
            avances = float(e.get("avances") or 0)
            cot_idv = float(e.get("cotisation_idv") or 0)
            cot_pat = float(e.get("cotisation_patronale") or 0)
            igr = float(e.get("igr") or 0)
            net = float(e.get("salaire_net") or 0)
            valeurs = [
                str(e.get("matricule") or ""),
                str(e.get("nom") or ""),
                str(e.get("prenom") or ""),
                str(e.get("numero_compte") or ""),
                str(e.get("fonction") or ""),
                str(e.get("telephone") or ""),
                f"{salaire_base:g}",
                f"{indemnite:g}",
                f"{prime:g}",
                f"{brut:g}",
                f"{avances:g}",
                f"{cot_idv:g}",
                f"{cot_pat:g}",
                f"{igr:g}",
                f"{net:.2f}",
            ]
            matricule = valeurs[0]
            self._dates_enregistrement[matricule] = str(
                e.get("created_at") or ""
            )
            self._dates_paiement[matricule] = str(
                e.get("date_paiement") or ""
            )
            self._ajouter_ligne_table(valeurs)
            cible = self.table_salaires.rowCount() - 1
            date_paiement = str(e.get("date_paiement") or "")
            self._dates_lignes.append(date_paiement)
            item_mat = self.table_salaires.item(cible, 0)
            if item_mat:
                item_mat.setData(Qt.UserRole, date_paiement)
        self._mettre_a_jour_total()
        # Trier la table par matricule (numerique croissant) a chaque rechargement
        self._trier_par_matricule()
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self._appliquer_filtres)

    def _trier_par_matricule(self):
        # Retirer la ligne Total avant le tri
        for row in range(self.table_salaires.rowCount()):
            item = self.table_salaires.item(row, 0)
            if item and item.text() == "Total":
                self.table_salaires.removeRow(row)
                break

        # Recuperer toutes les lignes de donnees
        lignes = []
        for r in range(self.table_salaires.rowCount()):
            valeurs = []
            for col in range(self.table_salaires.columnCount()):
                item = self.table_salaires.item(r, col)
                valeurs.append(item.text() if item else "")
            lignes.append(valeurs)

        # Trier A->Z par Matricule (colonne 0), insensible a la casse
        lignes_triees = sorted(
            lignes,
            key=lambda v: (
                int(v[0]) if (v[0] or "").strip().isdigit() else 10**9,
                (v[0] or "").strip().lower(),
            ),
        )

        # Reconstruire la table triee
        self.salaires = []
        self.table_salaires.setRowCount(0)
        for valeurs in lignes_triees:
            self._ajouter_ligne_table(valeurs)

        self._mettre_a_jour_total()

    def _mettre_a_jour_total(self):
        for row in range(self.table_salaires.rowCount()):
            item = self.table_salaires.item(row, 0)
            if item and item.text() == "Total":
                self.table_salaires.removeRow(row)
                break

        row = self.table_salaires.rowCount()
        self.table_salaires.insertRow(row)

        self.table_salaires.setSpan(row, 0, 1, 12)
        item_total = QTableWidgetItem("Total")
        item_total.setTextAlignment(Qt.AlignCenter)
        self.table_salaires.setItem(row, 0, item_total)

        total_igr = 0.0
        total_net = 0.0
        for r in range(row):
            if self.table_salaires.isRowHidden(r):
                continue
            try:
                total_igr += float(self.table_salaires.item(r, 13).text() or 0)
            except (ValueError, AttributeError):
                pass
            try:
                total_net += float(self.table_salaires.item(r, 14).text() or 0)
            except (ValueError, AttributeError):
                pass

        police = QFont()
        police.setBold(True)
        rouge = QColor("red")

        item_igr = QTableWidgetItem(f"{total_igr:,.2f}")
        item_igr.setFont(police)
        item_igr.setForeground(rouge)
        item_igr.setTextAlignment(Qt.AlignCenter)
        self.table_salaires.setItem(row, 13, item_igr)

        item_net = QTableWidgetItem(f"{total_net:,.2f}")
        item_net.setFont(police)
        item_net.setForeground(rouge)
        item_net.setTextAlignment(Qt.AlignCenter)
        self.table_salaires.setItem(row, 14, item_net)

    def charger_employes(self):
        self.salaires.clear()
        self.table_salaires.setRowCount(0)
        try:
            employes = self.api_client.request(
                "GET", "/api/employees", authenticated=True
            ) or []
        except Exception as error:
            QMessageBox.warning(
                self, "Paie",
                "Impossible de charger les employés.\n\n" + str(error)
            )
            return

        for e in employes:
            salaire_net = float(e.get("salaire_net") or 0)
            valeurs = [
                str(e.get("matricule") or ""),
                str(e.get("nom") or ""),
                str(e.get("prenom") or ""),
                str(e.get("numero_compte") or ""),
                str(e.get("service_affecte") or ""),
                f"{salaire_net:g}",
                "0",
                "0",
                f"{salaire_net:g}",
                "0",
                "0",
                "0",
                "0",
                f"{salaire_net:g}",
            ]
            self._ajouter_ligne_table(valeurs)
        self._mettre_a_jour_total()

    def _ajouter_ligne_table(self, valeurs):
        self.salaires.append(list(valeurs))
        row = self.table_salaires.rowCount()
        self.table_salaires.insertRow(row)
        for col, valeur in enumerate(valeurs):
            item = QTableWidgetItem(valeur)
            item.setTextAlignment(Qt.AlignCenter)
            self.table_salaires.setItem(row, col, item)
        self._mettre_a_jour_total()

    def supprimer_salaire(self):
        row = self.table_salaires.currentRow()
        if row < 0:
            QMessageBox.warning(
                self, "Sélection requise",
                "Veuillez sélectionner un salaire dans la table."
            )
            return

        nom = self.table_salaires.item(row, 1).text()
        reponse = QMessageBox.question(
            self, "Confirmation",
            f"Voulez-vous vraiment supprimer le salaire de {nom} ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return

        matricule = self.table_salaires.item(row, 0).text()
        try:
            self.api_client.request(
                "DELETE", f"/api/payroll/{matricule}", authenticated=True
            )
        except Exception:
            pass
        self.table_salaires.removeRow(row)
        self._mettre_a_jour_total()
        if row < len(self.salaires):
            self.salaires.pop(row)

    # ---------------- Onglet Bulletin de paie ----------------
    def _creer_onglet_bulletin(self):
        page = QWidget()
        layout = QVBoxLayout(page)

        form = QFormLayout()
        self.input_matricule_bulletin = QLineEdit()
        self.input_matricule_bulletin.setPlaceholderText("Matricule")
        form.addRow("Matricule :", self.input_matricule_bulletin)
        self.input_telephone_bulletin = QLineEdit()
        self.input_telephone_bulletin.setReadOnly(True)
        form.addRow("N Tél. :", self.input_telephone_bulletin)
        self.input_adresse_bulletin = QLineEdit()
        self.input_adresse_bulletin.setReadOnly(True)
        form.addRow("Adresse :", self.input_adresse_bulletin)

        self.combo_mois_bulletin = QComboBox()
        self.combo_mois_bulletin.addItems(MOIS)
        form.addRow("Mois :", self.combo_mois_bulletin)

        self.spin_annee_bulletin = QSpinBox()
        self.spin_annee_bulletin.setRange(2000, 2100)
        self.spin_annee_bulletin.setValue(2026)
        form.addRow("Année :", self.spin_annee_bulletin)

        self.date_debut_paie = QDateEdit()
        self.date_debut_paie.setCalendarPopup(True)
        self.date_debut_paie.setDisplayFormat("dd/MM/yy")
        self.date_debut_paie.setDate(QDate.currentDate().addDays(1 - QDate.currentDate().day()))
        form.addRow("Période du :", self.date_debut_paie)

        self.date_fin_paie = QDateEdit()
        self.date_fin_paie.setCalendarPopup(True)
        self.date_fin_paie.setDisplayFormat("dd/MM/yy")
        self.date_fin_paie.setDate(QDate.currentDate())
        form.addRow("Au :", self.date_fin_paie)

        self.date_paiement = QDateEdit()
        self.date_paiement.setCalendarPopup(True)
        self.date_paiement.setDisplayFormat("dd/MM/yy")
        self.date_paiement.setDate(QDate.currentDate())
        form.addRow("Paiement le :", self.date_paiement)

        self.combo_mode_paiement = QComboBox()
        self.combo_mode_paiement.addItems(
            ["Virement", "Espèces", "Chèque", "Mobile Money", "Autre"]
        )
        form.addRow("Par :", self.combo_mode_paiement)

        layout.addLayout(form)

        # Paramètres administratifs affichés sur le modle Word.
        identite = QGroupBox("Informations complémentaires du salarié")
        identite_form = QFormLayout(identite)
        self.input_categorie = QLineEdit()
        self.input_categorie.setReadOnly(True)
        self.input_emploi = QLineEdit()
        self.input_affectation = QLineEdit()
        self.input_niveau = QLineEdit()
        self.input_coefficient = QLineEdit()
        self.input_indice = QLineEdit()
        self.input_anciennete = QLineEdit()
        for label, widget in (
            ("Date de recrutement :", self.input_categorie),
            ("Emploi occupé :", self.input_emploi),
            ("Affectation :", self.input_affectation),
            ("Niveau :", self.input_niveau),
            ("Coefficient :", self.input_coefficient),
            ("Indice :", self.input_indice),
            ("Ancienneté :", self.input_anciennete),
        ):
            identite_form.addRow(label, widget)
        layout.addWidget(identite)

        actions = QHBoxLayout()
        btn_generer = QPushButton("Génèrer l'aperçu du bulletin")
        btn_generer.clicked.connect(self.generer_bulletin)
        btn_enregistrer_bulletin = QPushButton("Enregistrer")
        btn_enregistrer_bulletin.clicked.connect(self._enregistrer_bulletin)
        actions.addWidget(btn_generer)
        actions.addWidget(btn_enregistrer_bulletin)
        actions.addStretch()
        layout.addLayout(actions)

        # L'aperçu est affiché dans une fenêtre indpendante pour profiter
        # de toute la surface disponible et conserver le format du bulletin.
        self.apercu_bulletin = QTextEdit()
        self.apercu_bulletin.setReadOnly(True)
        self.apercu_bulletin.setPlaceholderText(
            "Sélectionnez un salarié puis générez son bulletin de paie."
        )
        self._html_bulletin_courant = ""

        actions_apercu = QHBoxLayout()
        self.btn_ouvrir_apercu = QPushButton("Ouvrir l'aperçu")
        self.btn_ouvrir_apercu.clicked.connect(self.ouvrir_apercu_bulletin)
        self.btn_export_pdf = QPushButton("Exporter en PDF")
        self.btn_export_pdf.clicked.connect(self.exporter_bulletin_pdf)
        self.btn_imprimer = QPushButton("Imprimer")
        self.btn_imprimer.clicked.connect(self.imprimer_bulletin)
        actions_apercu.addWidget(self.btn_ouvrir_apercu)
        actions_apercu.addWidget(self.btn_export_pdf)
        actions_apercu.addWidget(self.btn_imprimer)
        actions_apercu.addStretch()
        layout.addLayout(actions_apercu)

        self.tabs.addTab(page, "Bulletin de paie")
        self.tabs.setTabEnabled(1, False)

    def _enregistrer_tout_etat_salarial(self):
        """Enregistre toutes les fiches affichees avec la date choisie."""
        date_choisie = self.date_paiement_total.date().toString("yyyy-MM-dd")
        reponse = QMessageBox.question(
            self, "Enregistrer tout",
            "Enregistrer toutes les fiches affichees avec la date "
            + date_choisie + " ?",
            QMessageBox.Yes | QMessageBox.No
        )
        if reponse != QMessageBox.Yes:
            return
        enregistrees = 0
        erreurs = 0
        for r in range(self.table_salaires.rowCount()):
            item_mat = self.table_salaires.item(r, 0)
            if not item_mat or item_mat.text() == "Total":
                continue
            if self.table_salaires.isRowHidden(r):
                continue
            valeurs = [
                self.table_salaires.item(r, col).text()
                for col in range(self.table_salaires.columnCount())
            ]
            payload = {
                "matricule": valeurs[0],
                "nom": valeurs[1],
                "prenom": valeurs[2],
                "numero_compte": valeurs[3],
                "fonction": valeurs[4],
                "telephone": valeurs[5],
                "date_paiement": date_choisie,
                "salaire_base": float(valeurs[6] or 0),
                "indemnite": float(valeurs[7] or 0),
                "prime": float(valeurs[8] or 0),
                "salaire_brut": float(valeurs[9] or 0),
                "avances": float(valeurs[10] or 0),
                "cotisation_idv": float(valeurs[11] or 0),
                "cotisation_patronale": float(valeurs[12] or 0),
                "igr": float(valeurs[13] or 0),
                "salaire_net": float(valeurs[14] or 0),
            }
            try:
                self.api_client.request(
                    "POST", "/api/payroll", json=payload, authenticated=True
                )
                enregistrees += 1
            except Exception as error:
                erreurs += 1
                print("[ERREUR]", valeurs[0], error)
        self._charger_payroll()
        QMessageBox.information(
            self, "Enregistrement",
            str(enregistrees) + " fiche(s) enregistree(s) pour le "
            + date_choisie + "."
            + ("" if erreurs == 0 else "\n" + str(erreurs) + " erreur(s).")
        )

    def _formater_net(self, valeur):
        try:
            nombre = float(
                str(valeur)
                .replace(" ", "")
                .replace(",", "")
            )
            return f"{nombre:.0f}"
        except ValueError:
            return valeur

    def _lignes_etat_salaire(self):
        lignes = []
        table = self.table_salaires
        for row in range(table.rowCount()):
            def val(col):
                item = table.item(row, col)
                return (
                    item.text() if item else ""
                )

            nom_complet = " ".join(
                x for x in [val(1), val(2)]
                if x
            )
            lignes.append(
                [
                    str(row + 1),
                    nom_complet,
                    val(4),
                    self._formater_net(
                        val(14)
                    ),
                    val(3),
                ]
            )
        return lignes

    def _titre_etat_salaire(self):
        import datetime
        mois = ""
        combo = getattr(
            self, "combo_mois_paiement", None
        )
        if combo is not None:
            mois = combo.currentText() or ""
        return (
            "ETAT DE PAIEMENT DU MOIS DE "
            + mois.upper() + " "
            + str(datetime.date.today().year)
        )

    def _exporter_etat_salaire_excel(self):
        from pathlib import Path
        from PySide6.QtWidgets import (
            QFileDialog, QMessageBox,
        )
        lignes = self._lignes_etat_salaire()
        if not lignes:
            QMessageBox.information(
                self, "Export Excel",
                "Aucune ligne \u00e0 exporter."
            )
            return
        try:
            from openpyxl import Workbook
            from openpyxl.styles import (
                Font, Alignment, Border, Side,
            )
            from openpyxl.drawing.image import (
                Image as XLImage,
            )
        except ImportError:
            QMessageBox.warning(
                self, "Export Excel",
                "Le module openpyxl n'est pas "
                "install\u00e9.\n\n"
                "Installez-le avec :\n"
                "pip install openpyxl"
            )
            return
        wb = Workbook()
        ws = wb.active
        ws.title = "Etat Salarial"
        logo = (
            Path(__file__).resolve().parent.parent
            / "assets" / "images"
            / "logo_enoumeco_transparent.png"
        )
        titre = self._titre_etat_salaire()
        if logo.exists():
            img = XLImage(str(logo))
            img.width = 90
            img.height = 90
            ws.add_image(img, "A1")
        ws.merge_cells("B1:E1")
        cellule_titre = ws["B1"]
        cellule_titre.value = titre
        cellule_titre.font = Font(
            bold=True, size=18
        )
        cellule_titre.alignment = (
            Alignment(
                horizontal="center",
                vertical="center",
            )
        )
        ws.row_dimensions[1].height = 30
        entetes = [
            "N\u00b0",
            "Nom et Pr\u00e9nom",
            "Fonction",
            "Salaire Net",
            "N\u00b0 de Compte",
        ]
        bord = Border(
            left=Side(style="thin"),
            right=Side(style="thin"),
            top=Side(style="thin"),
            bottom=Side(style="thin"),
        )
        for col, entete in enumerate(
            entetes, start=1
        ):
            cellule = ws.cell(
                row=5, column=col,
                value=entete,
            )
            cellule.font = Font(bold=True)
            cellule.alignment = Alignment(
                horizontal="center",
                vertical="center",
            )
            cellule.border = bord
        for r, ligne in enumerate(
            lignes, start=6
        ):
            for col, valeur in enumerate(
                ligne, start=1
            ):
                cellule = ws.cell(
                    row=r, column=col,
                    value=valeur,
                )
                cellule.border = bord
                if col != 2:
                    cellule.alignment = (
                        Alignment(
                            horizontal="center"
                        )
                    )
        if lignes:
            derniere = 5 + len(lignes)
            cellule_label = ws.cell(
                row=derniere,
                column=1,
                value="TOTAL",
            )
            cellule_label.font = Font(
                bold=True
            )
            cellule_label.alignment = (
                Alignment(
                    horizontal="center"
                )
            )
            cellule_label.border = bord
            cellule_net = ws.cell(
                row=derniere,
                column=4,
            )
            cellule_net.font = Font(
                bold=True
            )
        largeurs = [8, 30, 20, 15, 20]
        for i, largeur in enumerate(
            largeurs, start=1
        ):
            ws.column_dimensions[
                chr(64 + i)
            ].width = largeur
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer l'export Excel",
            "etat_salaire.xlsx",
            "Fichiers Excel (*.xlsx)"
        )
        if not chemin:
            return
        if not chemin.lower().endswith(".xlsx"):
            chemin += ".xlsx"
        try:
            wb.save(chemin)
            QMessageBox.information(
                self, "Export Excel",
                "Excel export\u00e9 avec "
                "succ\u00e8s :\n" + chemin
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible d'exporter en Excel."
                "\n\n" + str(error)
            )

    def _exporter_etat_salaire_pdf(self):
        from pathlib import Path
        from PySide6.QtPrintSupport import (
            QPrinter,
        )
        from PySide6.QtGui import (
            QTextDocument,
        )
        from PySide6.QtWidgets import (
            QFileDialog, QMessageBox,
        )
        lignes = self._lignes_etat_salaire()
        if not lignes:
            QMessageBox.information(
                self, "Export PDF",
                "Aucune ligne \u00e0 exporter."
            )
            return
        logo_uri = (
            Path(__file__).resolve().parent.parent
            / "assets" / "images"
            / "logo_enoumeco_transparent.png"
        ).as_uri()
        titre = self._titre_etat_salaire()
        if lignes:
            lignes[-1][1] = "TOTAL"
        lignes_html = ""
        for ligne in lignes:
            cellules = ""
            for valeur in ligne:
                cellules += (
                    "<td align=\"center\">"
                    + valeur + "</td>"
                )
            lignes_html += (
                "<tr>" + cellules + "</tr>"
            )
        html = f"""
        <html>
        <body style="font-family:'Times New Roman', serif;">
            <table width="100%">
                <tr>
                    <td width="25%">
                        <img src="{logo_uri}" width="90">
                    </td>
                    <td width="75%" align="center" style="font-size:18pt; font-weight:bold;">
                        {titre}
                    </td>
                </tr>
            </table>
            <p style="margin-top:3cm;"></p>
            <table width="100%" border="1" cellspacing="0" cellpadding="4" style="border-collapse:collapse; font-size:11pt;">
                <tr style="background-color:#e8e8e8;">
                    <th align="center"><b>N\u00b0</b></th>
                    <th align="center"><b>Nom et Pr\u00e9nom</b></th>
                    <th align="center"><b>Fonction</b></th>
                    <th align="center"><b>Salaire Net</b></th>
                    <th align="center"><b>N\u00b0 de Compte</b></th>
                </tr>
                {lignes_html}
            </table>
        </body>
        </html>
        """
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer l'export PDF",
            "etat_salaire.pdf",
            "Fichiers PDF (*.pdf)"
        )
        if not chemin:
            return
        if not chemin.lower().endswith(".pdf"):
            chemin += ".pdf"
        try:
            printer = QPrinter(
                QPrinter.HighResolution
            )
            printer.setOutputFormat(
                QPrinter.PdfFormat
            )
            printer.setOutputFileName(chemin)
            doc = QTextDocument()
            doc.setHtml(html)
            doc.print_(printer)
            QMessageBox.information(
                self, "Export PDF",
                "PDF export\u00e9 avec "
                "succ\u00e8s :\n" + chemin
            )
        except Exception as error:
            QMessageBox.critical(
                self, "Erreur",
                "Impossible d'exporter en PDF."
                "\n\n" + str(error)
            )

    def _vider_table_etat_salarial(self):
        reponse = QMessageBox.question(
            self, "Confirmation",
            "Vider la table Etat Salarial ? Les donnees ne sont pas supprimees de la base.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return
        self.table_salaires.setRowCount(0)
        self.salaires.clear()
        self._dates_lignes = []
        print("[OK] Table Etat Salarial videe.")

    def _filtrer_tableau(self, texte):
        self._appliquer_filtres()

    def _appliquer_filtres(self):
        """Filtre la table uniquement par recherche texte (sans filtre de date)."""
        texte = self.recherche_salaires.text().strip().lower()
        for r in range(self.table_salaires.rowCount()):
            visible = True
            item_mat = self.table_salaires.item(r, 0)
            matricule = item_mat.text() if item_mat else ""
            if matricule.strip().lower() == "total":
                self.table_salaires.setRowHidden(r, False)
                continue
            if texte:
                visible = False
                for col in range(self.table_salaires.columnCount()):
                    item = self.table_salaires.item(r, col)
                    if item and texte in item.text().lower():
                        visible = True
                        break
            self.table_salaires.setRowHidden(r, not visible)
        if hasattr(self, "_mettre_a_jour_total"):
            self._mettre_a_jour_total()

    def _lignes_visibles(self):
        for r in range(self.table_salaires.rowCount()):
            if not self.table_salaires.isRowHidden(r):
                yield r

    def _exporter_pdf(self):
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Exporter en PDF",
            "etat_salarial.pdf", "PDF (*.pdf)"
        )
        if not chemin:
            return
        corps = []
        for r in self._lignes_visibles():
            cellules = []
            for col in range(self.table_salaires.columnCount()):
                item = self.table_salaires.item(r, col)
                cellules.append(
                    self._echapper_html(item.text() if item else "")
                )
            corps.append(
                "<tr>"
                + "".join(f"<td>{x}</td>" for x in cellules)
                + "</tr>"
            )
        entetes = "".join(
            "<th>" + self._echapper_html(lib) + "</th>"
            for lib in LIBELLES
        )
        document = QTextDocument()
        document.setHtml(
            "<h1>ETAT SALARIAL</h1>"
            "<p>Date d'export : "
            + QDate.currentDate().toString("dd/MM/yyyy")
            + "</p>"
            "<table border='1' cellspacing='0' cellpadding='4'>"
            "<tr>" + entetes + "</tr>"
            + "".join(corps)
            + "</table>"
        )
        imprimante = QPrinter(QPrinter.HighResolution)
        imprimante.setOutputFormat(QPrinter.PdfFormat)
        imprimante.setOutputFileName(chemin)
        document.print(imprimante)
        QMessageBox.information(
            self, "Export PDF", "PDF exporte : " + chemin
        )

    def _importer_excel(self):
        from PySide6.QtWidgets import QProgressDialog, QApplication
        from PySide6.QtCore import Qt

        chemin, _ = QFileDialog.getOpenFileName(
            self,
            "Importer un fichier Excel",
            "",
            "Fichiers Excel (*.xlsx *.csv);;Tous les fichiers (*)",
        )
        if not chemin:
            return
        lignes = []
        try:
            if chemin.lower().endswith(".csv"):
                with open(
                    chemin, "r", encoding="utf-8-sig", newline=""
                ) as fichier:
                    for ligne in csv.reader(fichier, delimiter=";"):
                        lignes.append(ligne)
            else:
                from openpyxl import load_workbook
                classeur = load_workbook(chemin, data_only=True)
                feuille = classeur.active
                for ligne in feuille.iter_rows(values_only=True):
                    lignes.append(
                        ["" if v is None else str(v) for v in ligne]
                    )
        except Exception as error:
            QMessageBox.warning(
                self, "Paie",
                "Impossible de lire le fichier :\n" + str(error)
            )
            return
        if not lignes:
            QMessageBox.warning(self, "Paie", "Fichier vide.")
            return

        def normaliser(texte):
            import unicodedata
            texte = unicodedata.normalize(
                "NFKD", str(texte or "")
            )
            texte = "".join(
                caractere for caractere in texte
                if not unicodedata.combining(caractere)
            )
            return texte.strip().lower()

        entete = [normaliser(col) for col in lignes[0]]
        print("[IMPORT] en-tetes detectes :", entete)
        if len(lignes) > 1:
            print("[IMPORT] premiere ligne :", lignes[1])

        def index_colonne(noms):
            for nom in noms:
                if nom in entete:
                    return entete.index(nom)
            return -1

        i_mat = index_colonne(["matricule"])
        i_nom = index_colonne(["nom"])
        i_prenom = index_colonne([
            "prenom", "prenoms", "prenom(s)",
        ])
        def index_contient(mots):
            for i, nom in enumerate(entete):
                if any(mot in nom for mot in mots):
                    return i
            return -1

        i_compte = index_contient(["compte", "rib"])
        i_fonction = index_contient([
            "fonction", "poste", "grade",
        ])

        i_tel = index_colonne([
            "tel", "tel.", "telephone", "n? telephone",
            "numero de telephone",
        ])
        i_net = index_colonne([
            "salaire net", "salaire_net", "net",
            "net a payer", "salaire",
        ])
        i_base = index_colonne([
            "salaire de base", "salaire_base", "salaire base",
        ])
        i_indemnite = index_colonne([
            "indemnite", "indemnité",
        ])
        i_prime = index_colonne(["prime"])
        i_brut = index_colonne([
            "salaire brut", "salaire_brut", "brut",
        ])
        i_avances = index_colonne([
            "avances et acompte", "avances", "avance",
        ])
        i_cot_idv = index_colonne([
            "cotisation idv", "cotisation_idv", "idv",
        ])
        i_cot_pat = index_colonne([
            "cotisation patronale", "cotisation_patronale",
        ])
        i_igr = index_colonne(["igr"])
        if i_mat < 0 or i_nom < 0:
            QMessageBox.warning(
                self, "Paie",
                "Les colonnes Matricule et Nom sont requises.\n\n"
                "En-tetes detectes : " + str(entete)
            )
            return

        # Separer la ligne Total du fichier des lignes de donnees
        ligne_total_import = None
        lignes_donnees = []
        for l in lignes[1:]:
            if l and str(l[0]).strip().lower() == "total":
                ligne_total_import = l
            else:
                lignes_donnees.append(l)
        total = len(lignes_donnees)
        progression = QProgressDialog(
            "Import des employes en cours...", None, 0, total, self
        )
        progression.setWindowTitle("Import Excel")
        progression.setWindowModality(Qt.WindowModal)
        progression.setMinimumDuration(0)
        progression.show()
        progression.setValue(0)

        compteur = 0
        erreurs = []

        def valeur(ligne, i):
            if i < 0 or i >= len(ligne):
                return ""
            contenu = ligne[i]
            return "" if contenu is None else str(contenu).strip()

        for numero, ligne in enumerate(lignes_donnees, start=1):
            progression.setValue(numero - 1)
            progression.setLabelText(
                "Import : " + str(numero) + " / " + str(total)
            )
            QApplication.processEvents()
            if progression.wasCanceled():
                break

            matricule = valeur(ligne, i_mat)
            if not matricule:
                continue
            def nombre(ligne, i):
                texte = valeur(ligne, i)
                texte = texte.replace(",", ".").replace(" ", "")
                try:
                    return float(texte) if texte else 0.0
                except ValueError:
                    return 0.0

            payload = {
                "matricule": matricule,
                "nom": valeur(ligne, i_nom),
                "prenom": valeur(ligne, i_prenom),
                "numero_compte": valeur(ligne, i_compte),
                "fonction": valeur(ligne, i_fonction),
                "telephone": valeur(ligne, i_tel),
                "adresse": "",
                "email": "",
                "salaire_base": nombre(ligne, i_base),
                "indemnite": nombre(ligne, i_indemnite),
                "prime": nombre(ligne, i_prime),
                "salaire_brut": nombre(ligne, i_brut),
                "avances": nombre(ligne, i_avances),
                "cotisation_idv": nombre(ligne, i_cot_idv),
                "cotisation_patronale": nombre(ligne, i_cot_pat),
                "igr": nombre(ligne, i_igr),
                "salaire_net": nombre(ligne, i_net),
            }
            try:
                self.api_client.request(
                    "POST", "/api/payroll",
                    json=payload, authenticated=True,
                )
                compteur += 1
            except Exception as error:
                erreurs.append(matricule + " : " + str(error))

        progression.setValue(total)
        progression.close()

        print(
            "[IMPORT] lignes lues :", total,
            "| importees :", compteur,
            "| erreurs :", len(erreurs),
        )
        if erreurs:
            print("[IMPORT] premieres erreurs :", erreurs[:3])
            QMessageBox.warning(
                self, "Paie",
                str(len(erreurs)) + " erreur(s) d import.\n\n"
                + "\n".join(erreurs[:3])
            )
        # Si le fichier contient une ligne Total, remplacer la ligne Total auto-gener?e
        if ligne_total_import:
            for r in range(self.table_salaires.rowCount()):
                item_mat = self.table_salaires.item(r, 0)
                if item_mat and item_mat.text().strip().lower() == "total":
                    for col, valeur in enumerate(ligne_total_import):
                        if col < self.table_salaires.columnCount():
                            item = QTableWidgetItem("" if valeur is None else str(valeur))
                            item.setTextAlignment(Qt.AlignCenter)
                            self.table_salaires.setItem(r, col, item)
                    break
        else:
            self._mettre_a_jour_total()
        QMessageBox.information(
            self, "Paie",
            str(compteur) + " employe(s) importe(s) sur "
            + str(total) + "."
        )

    def _exporter_excel(self):
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Exporter en Excel",
            "etat_salarial.csv", "CSV (*.csv)"
        )
        if not chemin:
            return
        with open(
            chemin, "w", newline="", encoding="utf-8-sig"
        ) as fichier:
            writer = csv.writer(fichier, delimiter=";")
            writer.writerow(LIBELLES)
            for r in self._lignes_visibles():
                writer.writerow([
                    self.table_salaires.item(r, col).text()
                    if self.table_salaires.item(r, col) else ""
                    for col in range(self.table_salaires.columnCount())
                ])
        QMessageBox.information(
            self, "Export Excel",
            "Fichier Excel (CSV) exporte : " + chemin
        )

    def _on_selection_paie(self):
        row = self.table_salaires.currentRow()
        actif = False
        if row >= 0:
            item = self.table_salaires.item(row, 0)
            if item and item.text().strip() and item.text() != "Total":
                actif = True
                self.input_matricule_bulletin.setText(item.text())
                self._afficher_coordonnees_bulletin(item.text())
        else:
            self.input_telephone_bulletin.clear()
            self.input_adresse_bulletin.clear()
        self.tabs.setTabEnabled(1, actif)

    def _afficher_coordonnees_bulletin(self, matricule):
        self.input_telephone_bulletin.clear()
        self.input_adresse_bulletin.clear()
        self.input_categorie.clear()
        try:
            fiches = self.api_client.request(
                "GET", "/api/payroll", authenticated=True
            ) or []
        except Exception as error:
            QMessageBox.warning(
                self, "Bulletin",
                "Impossible de recuperer les coordonnees.\n\n" + str(error)
            )
            return
        candidates = [
            f for f in fiches
            if str(f.get("matricule", "")) == str(matricule)
        ]
        fiche = max(
            candidates,
            key=lambda f: (
                1 if str(f.get("date_recrutement") or "").strip() else 0,
                int(f.get("id") or 0),
            ),
            default=None,
        )
        if fiche:
            self.input_telephone_bulletin.setText(
                str(fiche.get("telephone") or "")
            )
            self.input_adresse_bulletin.setText(
                str(fiche.get("adresse") or "")
            )
            date_recrutement = str(
                fiche.get("date_recrutement") or ""
            ).strip()
            parties = date_recrutement.split("-")
            if len(parties) == 3 and len(parties[0]) == 4:
                date_recrutement = "-".join(reversed(parties))
            self.input_categorie.setText(date_recrutement)


    def _lire_ligne_selectionnee(self):
        row = self.table_salaires.currentRow()
        if row < 0:
            return None
        item = self.table_salaires.item(row, 0)
        if not item or item.text() == "Total":
            return None
        valeurs = []
        for col in range(self.table_salaires.columnCount()):
            it = self.table_salaires.item(row, col)
            valeurs.append(it.text() if it else "")
        return valeurs

    @staticmethod
    def _montant_bulletin(valeur):
        """Formate les montants en KMF avec sparateurs de milliers."""
        try:
            nombre = float(str(valeur).replace(" ", "").replace(",", "."))
        except (TypeError, ValueError):
            nombre = 0.0
        return f"{nombre:,.0f}".replace(",", " ")

    @staticmethod
    def _echapper_html(valeur):
        return html.escape(str(valeur if valeur is not None else ""))

    @staticmethod
    def _calculer_anciennete(date_recrutement):
        from datetime import datetime, date
        import calendar

        texte = str(date_recrutement or "").strip()
        if not texte:
            return ""
        debut = None
        for format_date in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                debut = datetime.strptime(texte, format_date).date()
                break
            except ValueError:
                continue
        if debut is None:
            return ""
        fin = date.today()
        if debut > fin:
            return ""
        annees = fin.year - debut.year
        mois = fin.month - debut.month
        jours = fin.day - debut.day
        if jours < 0:
            mois -= 1
            mois_precedent = fin.month - 1 or 12
            annee_precedente = fin.year if fin.month > 1 else fin.year - 1
            jours += calendar.monthrange(
                annee_precedente, mois_precedent
            )[1]
        if mois < 0:
            annees -= 1
            mois += 12
        morceaux = []
        if annees:
            morceaux.append(
                str(annees) + (" an" if annees == 1 else " ans")
            )
        if mois:
            morceaux.append(str(mois) + " mois")
        if jours:
            morceaux.append(
                str(jours) + (" jour" if jours == 1 else " jours")
            )
        if not morceaux:
            return "0 jour"
        if len(morceaux) == 1:
            return morceaux[0]
        if len(morceaux) == 2:
            return morceaux[0] + " et " + morceaux[1]
        return ", ".join(morceaux[:-1]) + " et " + morceaux[-1]

    def generer_bulletin(self):
        valeurs = self._lire_ligne_selectionnee()
        if not valeurs:
            QMessageBox.warning(
                self, "Bulletin",
                "Veuillez d'abord sélectionner un employé dans la table Paie."
            )
            return

        (
            matricule, nom, prenom, numero_compte, fonction, tel,
            salaire_base, indemnite, prime, brut, avances,
            cot_idv, cot_pat, igr, net,
        ) = valeurs

        # Les coordonnées complmentaires sont lues dans la fiche de paie existante.
        fiche = {}
        try:
            fiches = self.api_client.request(
                "GET", "/api/payroll", authenticated=True
            ) or []
            candidates = [
                f for f in fiches
                if str(f.get("matricule", "")) == str(matricule)
            ]
            fiche = max(
                candidates,
                key=lambda f: (
                    1 if str(f.get("date_recrutement") or "").strip() else 0,
                    int(f.get("id") or 0),
                ),
                default={},
            )
        except Exception:
            pass

        def val(champ, defaut=""):
            return self._echapper_html(fiche.get(champ, defaut))

        mois = self.combo_mois_bulletin.currentText()
        annee = self.spin_annee_bulletin.value()
        debut = self.date_debut_paie.date().toString("dd/MM/yy")
        fin = self.date_fin_paie.date().toString("dd/MM/yy")
        paiement = self.date_paiement.date().toString("dd/MM/yy")
        mode = self._echapper_html(self.combo_mode_paiement.currentText())

        # Paramètres saisis dans l'onglet, ou valeurs ventuellement disponibles dans la fiche.
        date_recrutement_fiche = str(
            fiche.get("date_recrutement") or ""
        ).strip()
        parties = date_recrutement_fiche.split("-")
        if len(parties) == 3 and len(parties[0]) == 4:
            date_recrutement_fiche = "-".join(reversed(parties))
        categorie = self._echapper_html(
            self.input_categorie.text().strip()
            or date_recrutement_fiche
        )
        emploi = self._echapper_html(self.input_emploi.text().strip() or fonction)
        affectation = self._echapper_html(self.input_affectation.text().strip() or fiche.get("affectation", ""))
        niveau = self._echapper_html(self.input_niveau.text().strip() or fiche.get("niveau", ""))
        coefficient = self._echapper_html(self.input_coefficient.text().strip() or fiche.get("coefficient", ""))
        indice = self._echapper_html(self.input_indice.text().strip() or fiche.get("indice", ""))
        anciennete_calculee = self._calculer_anciennete(
            fiche.get("date_recrutement")
        )
        anciennete = self._echapper_html(
            anciennete_calculee
            or self.input_anciennete.text().strip()
            or fiche.get("anciennete", "")
        )

        base = float(salaire_base or 0)
        indem = float(indemnite or 0)
        prime_n = float(prime or 0)
        brut_n = float(brut or (base + indem + prime_n))
        avance_n = float(avances or 0)
        cot_sal = float(cot_idv or 0)
        cot_pat_n = float(cot_pat or 0)
        igr_n = float(igr or 0)
        net_n = float(net or (brut_n - avance_n - cot_sal - igr_n))

        # Les rubriques du modle Word restent configurables depuis la fiche payroll.
        rubriques = fiche.get("rubriques_bulletin") or []
        if not rubriques:
            rubriques = [
                {"code": "100", "libelle": "Salaire mensuel", "base": base,
                 "taux_salarial": "", "gain": base, "retenue_salariale": "",
                 "taux_patronal": "", "retenue_patronale": ""},
                {"code": "72090", "libelle": "Cotisation syndicale", "base": "",
                 "taux_salarial": "", "gain": "", "retenue_salariale": fiche.get("cotisation_syndicale", 0),
                 "taux_patronal": "", "retenue_patronale": ""},
                {"code": "80890", "libelle": "Retenue CRC 3%", "base": fiche.get("base_crc", ""),
                 "taux_salarial": fiche.get("taux_crc_salarial", "3,0"), "gain": "",
                 "retenue_salariale": cot_sal, "taux_patronal": "", "retenue_patronale": ""},
                {"code": "81430", "libelle": "Charge patronale CRC 5%", "base": fiche.get("base_crc_patronale", ""),
                 "taux_salarial": "", "gain": "", "retenue_salariale": "",
                 "taux_patronal": fiche.get("taux_crc_patronal", "5,0"), "retenue_patronale": cot_pat_n},
                {"code": "81410", "libelle": "Indemnité", "base": "",
                 "taux_salarial": "", "gain": indem, "retenue_salariale": "",
                 "taux_patronal": "", "retenue_patronale": ""},
            ]

        def cell(x):
            return self._echapper_html(x) if x not in (None, "") else "&#160;"

        lignes = []
        total_gains = 0.0
        total_retenues = 0.0
        total_patronal = 0.0
        for r in rubriques:
            gain = float(r.get("gain") or 0)
            retenue = float(r.get("retenue_salariale") or 0)
            patronal = float(r.get("retenue_patronale") or 0)
            total_gains += gain
            total_retenues += retenue
            total_patronal += patronal
            lignes.append(
                "<tr>"
                f"<td class='code'>{cell(r.get('code'))}</td>"
                f"<td class='designation'>{cell(r.get('libelle'))}</td>"
                f"<td class='num'>{cell(r.get('base'))}</td>"
                f"<td class='num'>{cell(r.get('taux_salarial'))}</td>"
                f"<td class='num'>{cell(self._montant_bulletin(gain) if gain else '')}</td>"
                f"<td class='num'>{cell(self._montant_bulletin(retenue) if retenue else '')}</td>"
                f"<td class='num'>{cell(r.get('taux_patronal'))}</td>"
                f"<td class='num'>{cell(self._montant_bulletin(patronal) if patronal else '')}</td>"
                "</tr>"
            )

        total_brut = float(fiche.get("total_brut") or brut_n)
        total_cot_sal = float(fiche.get("total_cotisations_salariales") or cot_sal)
        total_cot_pat = float(fiche.get("total_cotisations_patronales") or cot_pat_n)
        net_imposable = float(fiche.get("net_imposable") or (brut_n - cot_sal + indem))
        cumul_brut = float(fiche.get("cumul_brut") or (brut_n * max(1, int(mois in MOIS) and MOIS.index(mois)+1)))
        cumul_imposable = float(fiche.get("cumul_imposable") or (net_imposable * max(1, MOIS.index(mois)+1)))
        cumul_sal = float(fiche.get("cumul_charges_salariales") or total_cot_sal * max(1, MOIS.index(mois)+1))
        cumul_pat = float(fiche.get("cumul_charges_patronales") or total_cot_pat * max(1, MOIS.index(mois)+1))
        heures = fiche.get("heures_supplementaires", 0)
        net_a_payer = float(fiche.get("net_a_payer") or net_n)

        # Données de congs : valeurs alimentes par la fiche employ si elles existent.
        repos_acquis = fiche.get("repos_acquis", "0,000")
        repos_reste = fiche.get("repos_reste", "0,000")
        repos_pris = fiche.get("repos_pris", "0,000")
        conges_acquis = fiche.get("conges_acquis", "30,000")
        conges_reste = fiche.get("conges_reste", "30,000")
        conges_pris = fiche.get("conges_pris", "0,000")

        logo_path = ""
        # Rsolution du logo facultative : ne dpend pas d'un chemin Windows cod en dur.
        try:
            from pathlib import Path
            candidates = [
                Path(__file__).resolve().parent / "assets" / "images" / "logo Enoumeco.png",
                Path(__file__).resolve().parent.parent / "assets" / "images" / "logo Enoumeco.png",
            ]
            logo_file = next((p for p in candidates if p.exists()), None)
            if logo_file:
                logo_path = logo_file.as_uri()
        except Exception:
            pass

        logo_html = f"<img class='logo' src='{logo_path}' />" if logo_path else ""
        html_doc = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
@page {{ size: A4 portrait; margin: 5mm; }}
* {{ box-sizing: border-box; }}
body {{ font-family: Arial, Helvetica, sans-serif; color:#202b3c; font-size:7.2pt; margin:0; padding:0; }}
.sheet {{ width:100%; margin:0 auto; }}
.school {{ text-align:center; line-height:1.12; font-size:9pt; font-weight:bold; color:#17365d; margin:0 auto 3px; }}
.school .sub {{ font-size:8pt; color:#41546d; }}
.school .contact {{ font-size:6.7pt; font-weight:normal; color:#53657a; }}
.logo {{ max-height:35px; max-width:70px; }}
h1 {{ text-align:center; color:#17365d; font-size:13pt; margin:3px 0 5px; letter-spacing:1.4px; border-bottom:2px solid #bd9b55; padding-bottom:4px; }}
table {{ width:96%; margin:4px auto; border-collapse:collapse; table-layout:fixed; }}
td,th {{ border:1px solid #aab5c2; padding:2.5px 4px; vertical-align:middle; }}
th {{ background:#e8edf4; color:#17365d; font-weight:bold; }}
.meta td {{ height:19px; background:#f5f7fa; }}
.employee td {{ height:20px; }}
.right {{ text-align:right; }}
.center {{ text-align:center; }}
.bold {{ font-weight:bold; }}
.small {{ font-size:6.5pt; }}
.leave {{ margin-top:4px; }}
.leave th {{ font-weight:bold; }}
.leave td {{ height:17px; }}
.payroll {{ margin-top:4px; }}
.payroll th {{ text-align:center; font-size:6.6pt; background:#e5ebf3; }}
.payroll td {{ height:17px; }}
.payroll .code {{ width:7%; text-align:center; }}
.payroll .designation {{ width:35%; }}
.payroll .num {{ text-align:right; }}
.total-row td {{ font-weight:bold; background:#eef2f7; color:#17365d; }}
.cumul {{ margin:4px auto; width:96%; table-layout:fixed; }}
.cumul td {{ text-align:center; }}
.cumul td:nth-child(2), .cumul td:nth-child(3) {{ text-align:left; }}
.cumul th, .cumul td {{ padding:1px 2px; font-size:5pt; }}
.cumul th:nth-child(2), .cumul th:nth-child(3) {{ width:22%; }}
.cumul td:nth-child(1), .cumul td:nth-child(2) {{ width:22%; font-size:4.8pt; text-align:left; white-space:nowrap; }}
.cumul td br {{ line-height:1.1; }}
.cumul th {{ background:#e5ebf3; font-size:6.5pt; }}
.cumul td {{ text-align:center; height:19px; }}
.cumul th:last-child, .cumul td:last-child {{ background:#eaf2e8; color:#174b2b; font-weight:bold; font-size:8.5pt; }}
.footer {{ text-align:center; margin:5px auto 0; width:96%; font-size:4pt; text-align:center; color:#596779; border-top:1px solid #aab5c2; padding-top:3px; }}
</style>
</style></head><body><div class="sheet">
<div class="school">{logo_html}<div>Ecole de la Nouvelle Méthode de LEnseignement</div>
<div class="sub">Coranique &amp; Franco-Arabe</div>
<div class="contact">TEL : 763 43 00 - FAX : 7732080 - 3322080<br/>Moroni-Magoudjou</div></div>
<h1>BULLETIN DE PAIE</h1>
<table class="meta"><tr>
<td>Période du : <b>{debut}</b></td><td>au : <b>{fin}</b></td>
<td>Paiement le : <b>{paiement}</b></td><td>par : <b>{mode}</b></td></tr></table>
<table class="employee"><tr>
<td colspan="2">Nom et Prnom : <b>{self._echapper_html(nom)} {self._echapper_html(prenom)}</b><br/>Adresse : {val('adresse')}<br/>Tél : {val('telephone')}</td>
<td colspan="2">Date de recrutement : <b>{categorie}</b><br/>Emploi occupé : <b>{emploi}</b><br/>Affectation : <b>{affectation}</b></td>
</tr><tr>
<td>Matricule<br/><b>{self._echapper_html(matricule)}</b></td>
<td>Niveau<br/><b>{niveau}</b></td>
<td>Coefficient<br/><b>{coefficient}</b></td>
<td>Indice<br/><b>{indice}</b></td>
</tr><tr>
<td>Ancienneté : <b>{anciennete}</b></td>
<td colspan="3">N° de Compte : <b>{self._echapper_html(numero_compte)}</b></td>
</tr></table>
<table class="leave"><tr><th rowspan="2">Droits</th><th colspan="3">Repos compensateur</th><th colspan="3">Congés</th></tr>
<tr><th>Acquis</th><th>Reste à prendre</th><th>Pris</th><th>Acquis</th><th>Reste à prendre</th><th>Pris</th></tr>
<tr><td>Repos comp.</td><td class="center">{cell(repos_acquis)}</td><td class="center">{cell(repos_reste)}</td><td class="center">{cell(repos_pris)}</td><td class="center"></td><td class="center"></td><td class="center"></td></tr>
<tr><td>Congés</td><td class="center"></td><td class="center"></td><td class="center"></td><td class="center">{cell(conges_acquis)}</td><td class="center">{cell(conges_reste)}</td><td class="center">{cell(conges_pris)}</td></tr>
<tr><td colspan="7">Dates de congs : du __________ au __________ ; du __________ au __________ ; du __________ au __________</td></tr></table>
<table class="payroll"><tr>
<th rowspan="2" style="width:7%">N</th><th rowspan="2" style="width:35%">Désignation</th><th rowspan="2" style="width:12%">Base</th>
<th colspan="3">Part salariale</th><th colspan="2">Part patronale</th></tr>
<tr><th style="width:8%">Taux</th><th style="width:12%">Gain</th><th style="width:12%">Retenue</th><th style="width:7%">Taux</th><th style="width:7%">Retenue</th></tr>
{''.join(lignes)}
<tr class="total-row"><td colspan="4" class="right">Total Brut</td><td class="num">{self._montant_bulletin(total_brut)}</td><td></td><td></td><td></td></tr>
<tr class="total-row"><td colspan="4" class="right">Total Cotisations</td><td></td><td class="num">{self._montant_bulletin(total_cot_sal)}</td><td></td><td class="num">{self._montant_bulletin(total_cot_pat)}</td></tr>
</table>
<table class="cumul" align="center" border="1" cellspacing="0" style="border-collapse:collapse;"><tr><th rowspan="2" style="width:12%; border:1px solid #9aa7b5; font-size:7pt; padding:1px 2px;">Cumuls</th><th style="width:17%; border:1px solid #9aa7b5; font-size:7pt; padding:1px 2px;">Salaire brut</th><th style="width:17%; border:1px solid #9aa7b5; font-size:7pt; padding:1px 2px;">Net imposable</th><th style="width:15%; border:1px solid #9aa7b5; font-size:7pt; padding:1px 2px;">Charges salariales</th><th style="width:15%; border:1px solid #9aa7b5; font-size:7pt; padding:1px 2px;">Charges patronales</th><th style="width:10%; border:1px solid #9aa7b5; font-size:7pt; padding:1px 2px;">Heures sup.</th><th rowspan="2" style="width:14%; border:1px solid #9aa7b5; font-size:7pt; padding:1px 2px;">NET  PAYER<br/><b>{self._montant_bulletin(net_a_payer)}</b></th></tr>
<tr><td style="width:17%; text-align:left; white-space:nowrap; border:1px solid #9aa7b5; font-size:5pt; padding:1px 2px;">Période : {self._montant_bulletin(brut_n)}<br/>Année : {self._montant_bulletin(cumul_brut)}</td>
<td style="width:17%; text-align:left; white-space:nowrap; border:1px solid #9aa7b5; font-size:5pt; padding:1px 2px;">Période : {self._montant_bulletin(net_imposable)}<br/>Année : {self._montant_bulletin(cumul_imposable)}</td>
<td style="width:15%; border:1px solid #9aa7b5; font-size:5pt; padding:1px 2px;">Période : {self._montant_bulletin(total_cot_sal)}<br/>Année : {self._montant_bulletin(cumul_sal)}</td>
<td style="width:15%; border:1px solid #9aa7b5; font-size:5pt; padding:1px 2px;">Période : {self._montant_bulletin(total_cot_pat)}<br/>Année : {self._montant_bulletin(cumul_pat)}</td>
<td style="width:10%; border:1px solid #9aa7b5; font-size:5pt; padding:1px 2px;">Période : {cell(heures)}<br/>Année : {cell(fiche.get('cumul_heures_supplementaires', 0))}</td></tr></table><div class="footer" style="text-align:center;">Conserver ce bulletin de paie sans limitation de dure, en aucun cas il n'est délivré<br/>de duplicata du présent bulletin.</div>
</div></body></html>"""

        self._bulletin_courant = {
            "matricule": matricule, "nom": nom, "prenom": prenom,
            "fonction": fonction, "numero_compte": numero_compte,
            "mois": mois, "annee": annee,
            "periode_debut": debut, "periode_fin": fin,
            "date_paiement": paiement, "mode_paiement": mode,
            "categorie": categorie, "emploi": emploi, "affectation": affectation,
            "niveau": niveau, "coefficient": coefficient, "indice": indice,
            "anciennete": anciennete,
            "salaire_base": base, "indemnite": indem, "prime": prime_n,
            "salaire_brut": brut_n, "avances": avance_n,
            "cotisation_idv": cot_sal, "cotisation_patronale": cot_pat_n,
            "igr": igr_n, "salaire_net": net_n,
            "rubriques_bulletin": rubriques,
        }
        self._html_bulletin_courant = html_doc
        self.apercu_bulletin.setHtml(html_doc)
        self.ouvrir_apercu_bulletin()

    def ouvrir_apercu_bulletin(self):
        if not self._html_bulletin_courant:
            QMessageBox.information(
                self, "Aperçu du bulletin",
                "Veuillez d'abord générer un bulletin."
            )
            return

        if not getattr(self, "_dialog_apercu_bulletin", None):
            self._dialog_apercu_bulletin = QDialog(self)
            self._dialog_apercu_bulletin.setWindowTitle("Aperçu intégral du bulletin de paie")
            self._dialog_apercu_bulletin.resize(1250, 850)
            self._dialog_apercu_bulletin.setMinimumSize(950, 650)
            dialog_layout = QVBoxLayout(self._dialog_apercu_bulletin)

            self._vue_apercu_bulletin = QTextEdit()
            self._vue_apercu_bulletin.setReadOnly(True)
            self._vue_apercu_bulletin.setStyleSheet(
                "QTextEdit { background: #e9edf2; border: 0; padding: 12px; }"
            )
            dialog_layout.addWidget(self._vue_apercu_bulletin)

            boutons = QHBoxLayout()
            btn_pdf = QPushButton("Exporter en PDF")
            btn_pdf.clicked.connect(self.exporter_bulletin_pdf)
            btn_print = QPushButton("Imprimer")
            btn_print.clicked.connect(self.imprimer_bulletin)
            btn_fermer = QPushButton("Fermer")
            btn_fermer.clicked.connect(self._dialog_apercu_bulletin.close)
            boutons.addWidget(btn_pdf)
            boutons.addWidget(btn_print)
            boutons.addStretch()
            boutons.addWidget(btn_fermer)
            dialog_layout.addLayout(boutons)

        self._vue_apercu_bulletin.setHtml(self._html_bulletin_courant)
        self._dialog_apercu_bulletin.show()
        self._dialog_apercu_bulletin.raise_()
        self._dialog_apercu_bulletin.activateWindow()

    def _document_pour_impression(self, printer):
        """Construit un document ddi  l'impression sur une seule page A4 portrait."""
        document = QTextDocument()
        document.setHtml(self._html_bulletin_courant)
        document.setDefaultFont(QFont("Arial", 7))
        document.setDocumentMargin(0)
        page_rect = printer.pageRect(QPrinter.Unit.Point)
        document.setPageSize(page_rect.size())
        document.setTextWidth(page_rect.width())

        # Rduit progressivement la police si le moteur Qt dtecte plus d'une page.
        # Les dimensions compactes du modle HTML sont conserves.
        taille = 7.0
        for _ in range(8):
            document.setDefaultFont(QFont("Arial", taille))
            document.adjustSize()
            document.setPageSize(page_rect.size())
            if document.pageCount() <= 1:
                break
            taille = max(5.4, taille - 0.2)
        return document

    def exporter_bulletin_pdf(self):
        if not self._html_bulletin_courant:
            QMessageBox.information(
                self, "Export PDF", "Veuillez d'abord générer un bulletin."
            )
            return

        from PySide6.QtWidgets import QFileDialog
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Exporter le bulletin en PDF",
            f"Bulletin_{self._bulletin_courant.get('matricule', 'salarie')}_"
            f"{self._bulletin_courant.get('mois', '')}_"
            f"{self._bulletin_courant.get('annee', '')}.pdf",
            "Fichiers PDF (*.pdf)"
        )
        if not chemin:
            return
        if not chemin.lower().endswith(".pdf"):
            chemin += ".pdf"

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(chemin)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Portrait)
        printer.setPageMargins(
            QMarginsF(5, 5, 5, 5), QPageLayout.Unit.Millimeter
        )
        printer.setFullPage(False)

        document = self._document_pour_impression(printer)
        document.print_(printer)

        QMessageBox.information(
            self, "Export PDF",
            f"Le bulletin PDF a t enregistré :\n{chemin}"
        )

    def imprimer_bulletin(self):
        if not self._html_bulletin_courant:
            QMessageBox.information(
                self, "Impression", "Veuillez d'abord générer un bulletin."
            )
            return

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        printer.setPageOrientation(QPageLayout.Orientation.Portrait)
        printer.setPageMargins(
            QMarginsF(5, 5, 5, 5), QPageLayout.Unit.Millimeter
        )
        printer.setFullPage(False)

        dialogue = QPrintDialog(printer, self)
        dialogue.setWindowTitle("Imprimer le bulletin de paie")
        if dialogue.exec() == QDialog.DialogCode.Accepted:
            document = self._document_pour_impression(printer)
            document.print_(printer)

    def _enregistrer_bulletin(self):
        if not getattr(self, "_bulletin_courant", None):
            QMessageBox.warning(
                self, "Bulletin",
                "Veuillez d abord generer le bulletin."
            )
            return
        try:
            self.api_client.request(
                "POST", "/api/bulletins",
                json=self._bulletin_courant, authenticated=True
            )
        except Exception as error:
            QMessageBox.warning(
                self, "Bulletin",
                "Impossible d enregistrer le bulletin.\n\n" + str(error)
            )
            return
        QMessageBox.information(
            self, "Bulletin",
            "Bulletin enregistre pour "
            + self._bulletin_courant["matricule"]
            + " ("
            + self._bulletin_courant["mois"]
            + " "
            + str(self._bulletin_courant["annee"])
            + ")."
        )


    def _enregistrer_total_salaire(self):
        """Enregistre le Total Salaire Net de tous les employes
        avec sa date de paiement (meme calcul que la ligne Total)."""
        total_net = 0.0
        for r in range(self.table_salaires.rowCount()):
            item_mat = self.table_salaires.item(r, 0)
            if item_mat and item_mat.text() == "Total":
                continue
            item = self.table_salaires.item(r, 14)

            try:
                total_net += float(item.text() or 0)
            except (ValueError, AttributeError):
                pass
        date_paiement = self.date_paiement_total.date().toString(
            "yyyy-MM-dd"
        )
        try:
            self.api_client.request(
                "POST",
                "/api/payroll/paiements-salaire",
                json={
                    "date_paiement": date_paiement,
                    "montant_total": total_net,
                },
                authenticated=True,
            )
            QMessageBox.information(
                self, "Paie",
                "Total Salaire Net enregistre : "
                + f"{total_net:,.2f} KMF"
                + "\nDate de paiement : " + date_paiement
            )
        except Exception as error:
            QMessageBox.warning(
                self, "Paie",
                "Impossible d'enregistrer le total.\n\n" + str(error)
            )



