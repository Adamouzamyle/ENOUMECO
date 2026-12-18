# -*- coding: utf-8 -*-
from __future__ import annotations



from html import escape as html_escape
from pathlib import Path
from typing import Optional



from PySide6.QtCore import Qt, Signal, QMarginsF
from PySide6.QtGui import (
    QFont,
    QPageLayout,
    QPageSize,
    QPdfWriter,
    QPixmap,
    QTextDocument,
)
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)



from views.bulletin_settings_view import BulletinSettingsView




class BulletinView(QWidget):
    """Vue de gestion, aperçu, impression et export des bulletins élèves."""



    back_requested = Signal()
    bulletin_printed = Signal()



    NIVEAUX_DEVELOPPEMENT = ["A", "B", "C", "E"]



    def __init__(
        self,
        api_client,
        eleve_id="",
        eleve_nom="",
        eleve_prenom="",
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)



        self.api_client = api_client
        self.eleve_id = eleve_id
        self.eleve_nom = eleve_nom
        self.eleve_prenom = eleve_prenom



        self.student_data = {}
        self.notes_data = []
        self.entete_path = ""
        self.evaluation_rules = []



        self.init_ui()
        # Recharger les notes quand le bimestre change
        self.combo_bimestre.currentTextChanged.connect(
            self._on_bimestre_change
        )
        self.load_data()



    # ========================================================
    # INTERFACE PRINCIPALE
    # ========================================================
    def init_ui(self):
        self.setStyleSheet("""
            QWidget {
                background-color: #f5f7fb;
            }



            QPushButton {
                border-radius: 7px;
                padding: 9px 15px;
                font-weight: bold;
            }



            QPushButton#btnParametrage {
                background-color: #1e40af;
                color: white;
            }



            QPushButton#btnEdition {
                background-color: #16a34a;
                color: white;
            }



            QPushButton#btnImpression {
                background-color: #dc2626;
                color: white;
            }



            QPushButton#btnBack {
                background-color: #e5e7eb;
                color: #374151;
            }



            QGroupBox {
                background-color: white;
                border: 1px solid #d9dee8;
                border-radius: 10px;
                margin-top: 15px;
                padding-top: 15px;
                font-weight: bold;
                font-size: 13px;
                color: #1f2937;
            }



            QGroupBox::title {
                subcontrol-origin: margin;
                left: 15px;
                padding: 0 10px;
                color: #1e40af;
                background-color: white;
            }



            QTabWidget::pane {
                border: 1px solid #d9dee8;
                border-radius: 10px;
                background-color: white;
            }



            QTabBar::tab {
                background-color: #e5e7eb;
                padding: 10px 20px;
                border-radius: 8px 8px 0 0;
                margin-right: 2px;
            }



            QTabBar::tab:selected {
                background-color: white;
            }



            QLineEdit, QComboBox {
                background-color: white;
                border: 1px solid #d1d5db;
                border-radius: 6px;
                padding: 6px 10px;
                min-height: 20px;
                font-size: 12px;
            }



            QLineEdit:focus, QComboBox:focus {
                border: 2px solid #2563eb;
            }



            QLineEdit[readOnly="true"] {
                background-color: #f3f4f6;
                color: #1f2937;
                font-weight: 600;
            }



            QTableWidget {
                background-color: white;
                border: 1px solid #d1d5db;
                border-radius: 8px;
                gridline-color: #e5e7eb;
            }



            QTableWidget::item {
                padding: 8px;
            }



            QHeaderView::section {
                background-color: #f3f4f6;
                padding: 10px;
                border: 1px solid #d1d5db;
                font-weight: bold;
                color: #1f2937;
            }



            QLabel {
                font-size: 12px;
            }
        """)



        title = QLabel("📊 Gestion des Bulletins")
        title.setFont(QFont("Segoe UI", 24, QFont.Bold))
        title.setStyleSheet("color: #17365d;")



        subtitle = QLabel(
            "Édition, aperçu, impression et export des bulletins élèves"
        )
        subtitle.setStyleSheet("color: #64748b;")



        self.tabs = QTabWidget()



        self.tabs.addTab(
            self.create_edition_notes_tab(),
            "📝 Édition des notes",
        )



        self.tabs.addTab(
            self.create_parametrage_affichage_tab(),
            "⚙️ Paramétrage d'affichage",
        )



        self.tabs.addTab(
            self.create_apercu_tab(),
            "👁️ Aperçu du bulletin",
        )



        buttons_layout = QHBoxLayout()



        btn_back = QPushButton("← Retour au tableau de bord")
        btn_back.setObjectName("btnBack")
        btn_back.setFixedHeight(50)
        btn_back.clicked.connect(self.back_requested.emit)



        buttons_layout.addWidget(btn_back)
        buttons_layout.addStretch()



        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(15)
        main_layout.addWidget(title)
        main_layout.addWidget(subtitle)
        main_layout.addWidget(self.tabs)
        main_layout.addLayout(buttons_layout)



    # ========================================================
    # CHARGEMENT DES INFORMATIONS ÉLÈVE
    # ========================================================
    def load_data(self):
        """Affiche les données de l'élève sélectionné."""



        if not self.student_data:
            self.student_data = {
                "id": self.eleve_id,
                "nom": self.eleve_nom,
                "prenom": self.eleve_prenom,
            }



        if not self.eleve_id:
            self.clear_fields()
            return



        classe_nom = self._get_classe_nom()
        annee_nom = self._get_annee_nom()



        nom_complet = (
            f"{self.student_data.get('nom', '')} "
            f"{self.student_data.get('prenom', '')}"
        ).strip()



        date_naiss = self._format_date(
            self.student_data.get("date_naissance", "")
        )
        lieu_naiss = str(self.student_data.get("lieu_naissance", "") or "")
        sexe = str(self.student_data.get("sexe", "") or "")



        self.input_classe_selection.setText(classe_nom)
        self.input_annee_selection.setText(annee_nom)
        self.input_eleve_selection.setText(nom_complet)



        self.input_eleve_bulletin.setText(nom_complet)
        self.input_date_naissance_bulletin.setText(date_naiss)
        self.input_lieu_naissance_bulletin.setText(lieu_naiss)
        self.input_sexe_bulletin.setText(sexe)
        self.input_annee_bulletin.setText(annee_nom)
        self.input_classe_bulletin.setText(classe_nom)

        # NIS : matricule de l'élève
        self.input_nis.setText(
            str(
                self.student_data.get(
                    "matricule"
                ) or ""
            )
        )

        # Code : historique des codes de l'élève
        self.input_code.setText(
            str(self._code_annee_eleve() or "")
        )

        # Effectif : élèves de la même classe
        # et de la même année scolaire
        self.input_effectif.setText(
            str(self._calculer_effectif() or "")
        )

        # Rang : maternelle = appréciations,
        # primaire = moyenne de la période
        if self._est_classe_maternelle():
            self.input_rang.setText(
                str(
                    self._calculer_rang_maternelle()
                    or ""
                )
            )
        else:
            self.input_rang.setText(
                str(
                    self._calculer_rang_eleve()
                    or ""
                )
            )


        self._maj_affichage_maternelle()



    def clear_fields(self):
        """Vide les champs élèves lorsqu'aucun élève n'est sélectionné."""
        fields = [
            "input_classe_selection",
            "input_annee_selection",
            "input_eleve_selection",
            "input_eleve_bulletin",
            "input_date_naissance_bulletin",
            "input_lieu_naissance_bulletin",
            "input_sexe_bulletin",
            "input_annee_bulletin",
            "input_classe_bulletin",
        ]



        for attr in fields:
            if hasattr(self, attr):
                getattr(self, attr).clear()



    def _get_classe_nom(self):
        if self.student_data.get("classe_nom"):
            return str(self.student_data["classe_nom"])



        classe = self.student_data.get("classe")



        if isinstance(classe, dict):
            return str(classe.get("nom", "") or "")



        if isinstance(classe, str):
            return classe



        return ""



    def _get_classe_id(self):
        classe = self.student_data.get("classe")



        if isinstance(classe, dict):
            return classe.get("id")



        if isinstance(classe, (int, str)):
            return classe



        return self.student_data.get("classe_id")



    def _est_classe_maternelle(self):
        """Indique si l'élève appartient à une classe maternelle."""
        textes = []


        classe_nom = self._get_classe_nom()
        if classe_nom:
            textes.append(classe_nom)


        cles = [
            "categorie",
            "categorie_nom",
            "category",
            "category_nom",
            "classe_categorie",
        ]


        for cle in cles:
            valeur = self.student_data.get(cle)
            if valeur:
                textes.append(str(valeur))


        classe = self.student_data.get("classe")


        if isinstance(classe, dict):
            for cle in cles:
                valeur = classe.get(cle)
                if valeur:
                    textes.append(str(valeur))


        import re


        mots_maternelle = [
            "maternelle",
            "petite section",
            "moyenne section",
            "grande section",
        ]


        for texte in textes:
            texte_normalise = texte.lower().strip()


            if any(
                mot in texte_normalise
                for mot in mots_maternelle
            ):
                return True


            if re.search(
                r"\((ps|ms|gs)([-)]|$)",
                texte_normalise,
            ):
                return True


        return False


    def _maj_bilan_bimestre(self, texte=""):
        """Active le bilan uniquement pour le Bimestre 5."""
        if hasattr(self, "group_bilan"):
            est_bimestre_5 = (
                self.combo_bimestre.currentText() == "Bimestre 5"
            )


            self.group_bilan.setVisible(est_bimestre_5)
            self.group_bilan.setEnabled(est_bimestre_5)


    def _calculer_effectif(self):
        """Nombre d'élèves de la même classe
        et de la même année scolaire que l'élève."""
        if not self.eleve_id:
            return ""

        classe_id = (
            self.student_data.get("classe_id")
            or self.student_data.get("class_id")
        )
        annee_id = self.student_data.get(
            "school_year_id"
        )

        if not classe_id or not annee_id:
            return ""

        try:
            response = self.api_client.request(
                "GET",
                "/api/students",
                params={
                    "classe_id": classe_id,
                    "school_year_id": annee_id,
                    "page": 1,
                    "limit": 100,
                },
                authenticated=True,
            )
        except Exception:
            return ""

        if isinstance(response, list):
            items = response
        elif isinstance(response, dict):
            items = response.get("items") or []
        else:
            items = []

        return len(items)

    def _get_max_classe(self):
        """Note maximale par matière pour la classe.

        Compare les notes de tous les élèves de la même
        classe, même année scolaire et même bimestre.
        Résultat mis en cache par (classe, année, bimestre).
        """
        classe_id = self._get_classe_id()
        annee_id = self.student_data.get(
            "school_year_id"
        )
        bimestre = self.combo_bimestre.currentText()

        cle = (classe_id, annee_id, bimestre)
        if (
            getattr(self, "_max_classe_cle", None)
            == cle
            and hasattr(self, "_max_classe_cache")
        ):
            return self._max_classe_cache

        resultat = {}
        sommes = {}
        if not classe_id or not annee_id:
            return resultat

        try:
            resp = self.api_client.request(
                "GET",
                "/api/students",
                params={
                    "classe_id": classe_id,
                    "school_year_id": annee_id,
                    "page": 1,
                    "limit": 100,
                },
                authenticated=True,
            )
            eleves = (
                resp
                if isinstance(resp, list)
                else resp.get("items", [])
            )

            for e in eleves:
                eid = e.get("id")
                if not eid:
                    continue
                try:
                    r = self.api_client.request(
                        "GET",
                        f"/api/students/{eid}/notes"
                        f"?bimestre={bimestre}",
                        authenticated=True,
                    )
                except Exception:
                    continue

                notes = (
                    r
                    if isinstance(r, list)
                    else r.get("items", [])
                )
                for n in notes:
                    mat = str(
                        n.get("matiere") or ""
                    ).strip().lower()
                    note = self._to_float(
                        n.get("note_sur_20")
                    )
                    if mat and note is not None:
                        somme, nb = sommes.get(mat, (0.0, 0))
                        sommes[mat] = (somme + note, nb + 1)

            for mat, (somme, nb) in sommes.items():
                if nb > 0:
                    resultat[mat] = round(somme / nb, 2)
        except Exception:
            return {}

        self._max_classe_cle = cle
        self._max_classe_cache = resultat
        return resultat

    def _calculer_rang_maternelle(self):
        """Rang maternelle : score des appréciations.

        E (Acquis avec Excellence) = 4 pts,
        A (Acquis) = 3 pts,
        B (En voie d'acquisition) = 2 pts,
        C (Non acquis) = 1 pt.
        Classement par score total décroissant ;
        égalité de score = même rang.
        """
        scores = {
            "e": 4,
            "a": 3,
            "b": 2,
            "c": 1,
        }

        classe_id = self._get_classe_id()
        annee_id = self.student_data.get(
            "school_year_id"
        )
        bimestre = self.combo_bimestre.currentText()

        if (
            not classe_id
            or not annee_id
            or not bimestre
        ):
            return ""

        try:
            resp = self.api_client.request(
                "GET",
                "/api/students",
                params={
                    "classe_id": classe_id,
                    "school_year_id": annee_id,
                    "page": 1,
                    "limit": 100,
                },
                authenticated=True,
            )
            eleves = (
                resp
                if isinstance(resp, list)
                else resp.get("items", [])
            )

            totaux = {}
            for e in eleves:
                eid = e.get("id")
                if not eid:
                    continue
                try:
                    r = self.api_client.request(
                        "GET",
                        f"/api/students/{eid}/notes"
                        f"?bimestre={bimestre}",
                        authenticated=True,
                    )
                except Exception:
                    continue

                notes = (
                    r
                    if isinstance(r, list)
                    else r.get("items", [])
                )
                total = 0
                for n in notes:
                    niv = str(
                        n.get(
                            "niveau_developpement"
                        )
                        or ""
                    ).strip().lower()
                    total += scores.get(niv, 0)
                totaux[eid] = total

            if int(self.eleve_id) not in totaux:
                return ""

            mon_score = totaux[
                int(self.eleve_id)
            ]
            self._rang_ex_aequo = sum(
                1
                for t in totaux.values()
                if t == mon_score
            ) > 1
            return 1 + sum(
                1
                for t in totaux.values()
                if t > mon_score
            )

        except Exception:
            return ""

    def _calculer_rang_eleve(self):
        """Rang de l'élève selon la moyenne de la période.

        Compare les moyennes (notes x coefficients / total
        coefficients) de tous les élèves de la même classe,
        même année scolaire et même bimestre.
        """
        if not self.eleve_id:
            return ""

        classe_id = (
            self.student_data.get("classe_id")
            or self.student_data.get("class_id")
        )
        annee_id = self.student_data.get(
            "school_year_id"
        )
        bimestre = self.combo_bimestre.currentText()

        if not classe_id or not annee_id or not bimestre:
            return ""

        try:
            # Coefficients des matières de la classe
            resp_mat = self.api_client.request(
                "GET",
                f"/api/classes/{classe_id}/subjects",
                authenticated=True,
            )
            matieres = (
                resp_mat
                if isinstance(resp_mat, list)
                else resp_mat.get("items", [])
            )

            coefs = {}
            for m in matieres:
                nom = str(
                    m.get("subject_nom")
                    or m.get("matiere")
                    or m.get("nom")
                    or ""
                ).strip().lower()
                coef = self._to_float(
                    m.get("coefficient")
                )
                if nom and coef and coef > 0:
                    coefs[nom] = coef

            if matieres:
                pass

            # Élèves de la même classe + année
            resp = self.api_client.request(
                "GET",
                "/api/students",
                params={
                    "classe_id": classe_id,
                    "school_year_id": annee_id,
                    "page": 1,
                    "limit": 100,
                },
                authenticated=True,
            )
            eleves = (
                resp
                if isinstance(resp, list)
                else resp.get("items", [])
            )

            moyennes = {}
            for e in eleves:
                eid = e.get("id")
                if not eid:
                    continue
                try:
                    r = self.api_client.request(
                        "GET",
                        f"/api/students/{eid}/notes"
                        f"?bimestre={bimestre}",
                        authenticated=True,
                    )
                except Exception:
                    continue

                notes = (
                    r
                    if isinstance(r, list)
                    else r.get("items", [])
                )
                if notes and eid == self.eleve_id:
                    pass

                total = 0.0
                total_coef = 0.0
                for n in notes:
                    mat = str(
                        n.get("matiere") or ""
                    ).strip().lower()
                    note = self._to_float(
                        n.get("note_sur_20")
                    )
                    coef = coefs.get(mat)
                    if (
                        note is not None
                        and coef
                        and coef > 0
                    ):
                        total += note * coef
                        total_coef += coef

                if total_coef > 0:
                    moyennes[eid] = (
                        total / total_coef
                    )

            eleve_id_int = int(self.eleve_id)
            if eleve_id_int not in moyennes:
                return ""

            ma_moyenne = moyennes[eleve_id_int]

            # Rang : 1 + nombre de moyennes strictement
            # supérieures (égalité = même rang)
            rang = 1 + sum(
                1
                for m in moyennes.values()
                if m > ma_moyenne
            )
            self._rang_ex_aequo = sum(
                1
                for m in moyennes.values()
                if m == ma_moyenne
            ) > 1
            return rang

        except Exception:
            import traceback
            print(traceback.format_exc())
            return ""

    def _code_annee_eleve(self):
        """Retourne le code de l'élève depuis son historique.

        - Un seul code : l'afficher.
        - Plusieurs codes : afficher celui qui est figé
          (code_actif_id), sinon celui de l'année scolaire
          figée de l'élève, sinon le premier.
        """
        historique = (
            self.student_data.get("historique") or []
        )
        if not isinstance(historique, list):
            return ""
        if not historique:
            return ""

        # Un seul code -> l'afficher directement
        if len(historique) == 1:
            return str(
                historique[0].get("code") or ""
            )

        # Plusieurs codes -> celui qui est figé (actif)
        actif_id = self.student_data.get(
            "code_actif_id"
        )
        for item in historique:
            if item.get("id") == actif_id:
                return str(
                    item.get("code") or ""
                )

        # Sinon : celui de l'année scolaire figée
        annee_id = self.student_data.get(
            "school_year_id"
        )
        if annee_id:
            for item in historique:
                if item.get(
                    "school_year_id"
                ) == annee_id:
                    return str(
                        item.get("code") or ""
                    )

        # À défaut : le premier code
        return str(
            historique[0].get("code") or ""
        )

    def _maj_affichage_maternelle(self):
        """Adapte l'interface et recharge les matières si Maternelle."""
        est_maternelle = self._est_classe_maternelle()


        if hasattr(self, "group_comportement"):
            self.group_comportement.setVisible(
                not est_maternelle
            )


        if hasattr(self, "group_bilan"):
            self.group_bilan.setVisible(est_maternelle)


        if hasattr(self, "table_notes"):
            if est_maternelle:
                self._configurer_table_notes_maternelle()
            else:
                self._configurer_table_notes_classique()


        if self.eleve_id and self._get_classe_id():
            self.charger_matieres_classe()



    def _get_annee_nom(self):
        if self.student_data.get("school_year_libelle"):
            return str(self.student_data["school_year_libelle"])



        if self.student_data.get("annee_scolaire_libelle"):
            return str(self.student_data["annee_scolaire_libelle"])



        school_year = self.student_data.get("school_year")



        if isinstance(school_year, dict):
            return str(school_year.get("libelle", "") or "")



        if isinstance(school_year, str):
            return school_year



        return ""



    def _format_date(self, value):
        if not value:
            return ""



        value = str(value)[:10]



        try:
            year, month, day = value.split("-")
            return f"{day}/{month}/{year}"
        except ValueError:
            return value



    # ========================================================
    # ONGLET 1 : ÉDITION DES NOTES
    # ========================================================
    def create_edition_notes_tab(self):
        tab = QWidget()


        outer_layout = QVBoxLayout(tab)
        outer_layout.setContentsMargins(0, 0, 0, 0)


        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)


        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(10)



        group_selection = QGroupBox("Sélection")
        form = QGridLayout(group_selection)



        self.input_classe_selection = QLineEdit()
        self.input_classe_selection.setReadOnly(True)



        self.input_annee_selection = QLineEdit()
        self.input_annee_selection.setReadOnly(True)



        self.input_eleve_selection = QLineEdit()
        self.input_eleve_selection.setReadOnly(True)



        self.combo_bimestre = QComboBox()
        self.combo_bimestre.addItems([
            "Bimestre 1",
            "Bimestre 2",
            "Bimestre 3",
            "Bimestre 4",
            "Bimestre 5",
        ])
        self.combo_bimestre.currentTextChanged.connect(
            self._synchroniser_bimestre_sans_message
        )



        form.addWidget(QLabel("Classe :"), 0, 0)
        form.addWidget(self.input_classe_selection, 0, 1)
        form.addWidget(QLabel("Année scolaire :"), 0, 2)
        form.addWidget(self.input_annee_selection, 0, 3)



        form.addWidget(QLabel("Élève :"), 1, 0)
        form.addWidget(self.input_eleve_selection, 1, 1)
        form.addWidget(QLabel("Bimestre :"), 1, 2)
        form.addWidget(self.combo_bimestre, 1, 3)



        layout.addWidget(group_selection)



        group_notes = QGroupBox("Notes par matière")
        notes_layout = QVBoxLayout(group_notes)



        self.table_notes = QTableWidget()
        self.table_notes.setColumnCount(6)
        self.table_notes.setHorizontalHeaderLabels([
            "Matière",
            "Enseignant",
            "Note /10",
            "Coefficient",
            "Total",
            "Moyenne de la classe",
        ])



        self.table_notes.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_notes.setMinimumHeight(320)
        self.table_notes.itemChanged.connect(self.calculer_total)



        notes_layout.addWidget(self.table_notes)
        layout.addWidget(group_notes)



        # ----------------------------------------------------
        # BILAN DE FIN D'ANNÉE - MATERNELLE (Bimestre 5)
        # ----------------------------------------------------
        self.group_bilan = QGroupBox(
            "Bilan de fin d'année - Classes maternelles"
        )
        self.group_bilan.setEnabled(False)


        bilan_layout = QVBoxLayout(self.group_bilan)
        bilan_layout.setContentsMargins(8, 4, 8, 8)
        bilan_layout.setSpacing(4)


        self.table_bilan = QTableWidget(6, 3)
        self.table_bilan.setHorizontalHeaderLabels([
            "COMPETENCES",
            "MENTIONS D'OBSERVATIONS",
            "APPRECIATION GENERALE DE LA DIRECTION",
        ])


        self.table_bilan.verticalHeader().setVisible(False)


        header_bilan = self.table_bilan.horizontalHeader()
        header_bilan.setSectionResizeMode(0, QHeaderView.Stretch)
        header_bilan.setSectionResizeMode(1, QHeaderView.Fixed)
        header_bilan.setSectionResizeMode(2, QHeaderView.Stretch)


        self.table_bilan.setColumnWidth(1, 150)
        self.table_bilan.setFixedHeight(190)


        bilan_libelles = [
            "SOCIALISATION",
            "ATTITUDES SCOLAIRES",
            "DECOUVERTE DU MILIEU",
            "IMAGINATION ET CREATIVITE",
            "TARBIYAT/LANGUE ARABE",
            "LANGAGE",
        ]


        for row, libelle in enumerate(bilan_libelles):
            item_libelle = QTableWidgetItem(libelle)
            item_libelle.setFlags(
                item_libelle.flags() & ~Qt.ItemIsEditable
            )
            self.table_bilan.setItem(row, 0, item_libelle)


            combo = QComboBox()
            combo.addItems(["E", "A", "B", "C"])
            self.table_bilan.setCellWidget(row, 1, combo)


            self.table_bilan.setItem(row, 2, QTableWidgetItem(""))


        self.table_bilan.setRowHeight(0, 28)
        self.table_bilan.setRowHeight(1, 28)
        self.table_bilan.setRowHeight(2, 28)
        self.table_bilan.setRowHeight(3, 28)
        self.table_bilan.setRowHeight(4, 28)
        self.table_bilan.setRowHeight(5, 28)


        self.table_bilan.setSpan(1, 2, 5, 1)


        bilan_layout.addWidget(self.table_bilan)
        layout.addWidget(self.group_bilan)


        self.combo_bimestre.currentTextChanged.connect(
            self._maj_bilan_bimestre
        )
        self._maj_bilan_bimestre()



        btn_layout = QHBoxLayout()



        btn_reload = QPushButton("🔄 Recharger les matières")
        btn_reload.setObjectName("btnParametrage")
        btn_reload.clicked.connect(self.charger_matieres_classe)



        btn_enregistrer = QPushButton("💾 Enregistrer les notes")
        btn_enregistrer.setObjectName("btnEdition")
        btn_enregistrer.clicked.connect(self.enregistrer_notes)



        btn_layout.addWidget(btn_reload)
        btn_layout.addWidget(btn_enregistrer)

        btn_supprimer = QPushButton("\U0001F5D1 Supprimer")
        btn_supprimer.setObjectName("btnEdition")
        btn_supprimer.setToolTip(
            "Supprime la note des matières sélectionnées"
        )
        btn_supprimer.clicked.connect(self.supprimer_notes_selection)
        btn_layout.addWidget(btn_supprimer)

        self.table_notes.itemChanged.connect(self._verifier_note_max)
        btn_layout.addStretch()



        layout.addLayout(btn_layout)
        layout.addStretch()


        scroll.setWidget(container)
        outer_layout.addWidget(scroll)


        return tab



    def calculer_total(self, item):
        """Calcule automatiquement Total = Note × Coefficient."""



        if self._est_classe_maternelle():
            return



        if not item or item.column() == 4:
            return



        row = item.row()
        note_item = self.table_notes.item(row, 2)
        coef_item = self.table_notes.item(row, 3)



        note = self._to_float(note_item.text() if note_item else "")
        coefficient = self._to_float(coef_item.text() if coef_item else "")



        if note is None or coefficient is None:
            self.table_notes.blockSignals(True)
            self.table_notes.setItem(row, 4, QTableWidgetItem(""))
            self.table_notes.blockSignals(False)
            return



        total = round(note * coefficient, 2)



        total_item = QTableWidgetItem(self._format_number(total))
        total_item.setFlags(total_item.flags() & ~Qt.ItemIsEditable)



        self.table_notes.blockSignals(True)
        self.table_notes.setItem(row, 4, total_item)
        self.table_notes.blockSignals(False)



    def _configurer_table_notes_maternelle(self):
        """Configure le tableau pour une classe maternelle."""
        self.table_notes.blockSignals(True)
        self.table_notes.clearContents()
        self.table_notes.setColumnCount(3)
        self.table_notes.setHorizontalHeaderLabels([
            "Nom de la matière",
            "Enseignant",
            "Niveau développement",
        ])
        self.table_notes.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_notes.blockSignals(False)



    def _configurer_table_notes_classique(self):
        """Configure le tableau pour les classes non maternelles."""
        self.table_notes.blockSignals(True)
        self.table_notes.clearContents()
        self.table_notes.setColumnCount(6)
        self.table_notes.setHorizontalHeaderLabels([
            "Matière",
            "Enseignant",
            "Note /10",
            "Coefficient",
            "Total",
            "Moyenne de la classe",
        ])
        self.table_notes.horizontalHeader().setSectionResizeMode(
            QHeaderView.Stretch
        )
        self.table_notes.blockSignals(False)



    def _on_bimestre_change(self, _=None):
        """Recharge les matieres/notes du bimestre selectionne."""
        if self.eleve_id:
            self.charger_matieres_classe()

    def charger_matieres_classe(self):
        """Charge les matières de la classe et les notes enregistrées."""
        try:
            self._charger_matieres_classe_interne()
            est_mat = self._est_classe_maternelle()
            if est_mat:
                self._appliquer_mentions_auto()
            if hasattr(self, "group_assiduite_maternelle"):
                self.group_assiduite_maternelle.setVisible(est_mat)
            if hasattr(self, "group_assiduite_primaire"):
                self.group_assiduite_primaire.setVisible(not est_mat)
        except Exception:
            import traceback




            QMessageBox.critical(
                self,
                "Erreur",
                "Erreur lors du rechargement des matières :\n"
                + traceback.format_exc(),
            )


    def _charger_matieres_classe_interne(self):
        self.table_notes.setRowCount(0)



        if not self.eleve_id:
            QMessageBox.warning(
                self,
                "Aucun élève",
                "Veuillez d'abord sélectionner un élève.",
            )
            return



        classe_id = self._get_classe_id()



        if not classe_id:
            QMessageBox.warning(
                self,
                "Classe introuvable",
                "Impossible de déterminer la classe de l'élève.",
            )
            return



        try:
            response = self.api_client.request(
                "GET",
                f"/api/classes/{classe_id}/subjects?mes_matieres=1",
                authenticated=True,
            )
            matieres = (
                response
                if isinstance(response, list)
                else response.get("items", [])
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur",
                f"Erreur lors du chargement des matières : {e}",
            )
            return



        notes_existantes = {}
        bimestre = self.combo_bimestre.currentText()



        try:
            response = self.api_client.request(
                "GET",
                f"/api/students/{self.eleve_id}/notes?bimestre={bimestre}",
                authenticated=True,
            )
            notes_liste = (
                response
                if isinstance(response, list)
                else response.get("items", [])
            )




            for note in notes_liste:
                matiere_nom = str(note.get("matiere", "")).strip().lower()
                note_value = note.get("note_sur_20")
                niveau_value = note.get("niveau_developpement")



                if matiere_nom:
                    note_propre = (
                        note_value
                        if note_value not in (None, "", "—")
                        else ""
                    )
                    niveau_propre = (
                        niveau_value
                        if niveau_value not in (None, "", "—")
                        else ""
                    )
                    if note_propre or niveau_propre:
                        notes_existantes[matiere_nom] = {
                            "note": note_propre,
                            "niveau": niveau_propre,
                        }







        except Exception:
            notes_existantes = {}

        # Moyennes des Devoirs Scolaires -> note de la matiere
        try:
            if not self._est_classe_maternelle():
                import urllib.parse as _up
                sd = self.student_data or {}
                annee_id = sd.get("school_year_id")
                if not annee_id and isinstance(sd.get("school_year"), dict):
                    annee_id = sd["school_year"].get("id")
                chemin = (
                    f"/api/devoirs/moyennes?student_id={self.eleve_id}"
                    f"&bimestre={_up.quote(str(bimestre))}"
                )
                if annee_id:
                    chemin += f"&school_year_id={annee_id}"
                rep_moy = self.api_client.request(
                    "GET", chemin, authenticated=True
                )
                for m in (rep_moy if isinstance(rep_moy, list) else []):
                    cle = str(m.get("matiere", "")).strip().lower()
                    val = m.get("moyenne")
                    if not cle or val is None:
                        continue
                    texte = ("%.2f" % float(val)).rstrip("0").rstrip(".")
                    existant = notes_existantes.get(cle)
                    if not isinstance(existant, dict):
                        existant = {"note": "", "niveau": ""}
                    existant["note"] = texte
                    notes_existantes[cle] = existant
        except Exception:
            pass



        est_maternelle = self._est_classe_maternelle()



        if est_maternelle:
            self._configurer_table_notes_maternelle()
        else:
            self._configurer_table_notes_classique()



        self.table_notes.blockSignals(True)
        self.table_notes.setRowCount(len(matieres))


        self.matieres_descriptions = {}



        for row, matiere in enumerate(matieres):
            nom = (
                matiere.get("subject_nom")
                or matiere.get("nom", "")
                or (matiere.get("subject", {}) or {}).get("nom", "")
            )



            enseignant = (
                matiere.get("enseignant", "")
                or matiere.get("teacher_name", "")
                or ""
            )


            description = (
                matiere.get("description", "")
                or matiere.get("subject_description", "")
                or (matiere.get("subject", {}) or {}).get("description", "")
                or ""
            )


            self.matieres_descriptions[str(nom).strip()] = str(description)





            note_enregistree = notes_existantes.get(
                str(nom).strip().lower(),
                {},
            )



            if isinstance(note_enregistree, dict):
                note_value = note_enregistree.get("note", "")
                niveau_value = note_enregistree.get("niveau", "")
            else:
                note_value = note_enregistree
                niveau_value = ""



            self.table_notes.setItem(
                row,
                0,
                QTableWidgetItem(str(nom)),
            )
            self.table_notes.setItem(
                row,
                1,
                QTableWidgetItem(str(enseignant)),
            )



            if est_maternelle:
                combo = QComboBox()
                combo.addItem("")  # Vide par défaut
                combo.addItems(self.NIVEAUX_DEVELOPPEMENT)



                if str(niveau_value).strip().upper() in (
                    self.NIVEAUX_DEVELOPPEMENT
                ):
                    combo.setCurrentText(
                        str(niveau_value).strip().upper()
                    )



                self.table_notes.setCellWidget(row, 2, combo)
                continue



            coefficient = matiere.get("coefficient", "")



            self.table_notes.setItem(
                row,
                2,
                QTableWidgetItem(str(note_value)),
            )
            self.table_notes.setItem(
                row,
                3,
                QTableWidgetItem(str(coefficient)),
            )



            note_val = self._to_float(note_value)
            coefficient_val = self._to_float(coefficient)



            total_text = ""
            if note_val is not None and coefficient_val is not None:
                total_text = self._format_number(
                    round(note_val * coefficient_val, 2)
                )



            total_item = QTableWidgetItem(total_text)
            total_item.setFlags(total_item.flags() & ~Qt.ItemIsEditable)
            self.table_notes.setItem(row, 4, total_item)

            # Moyenne de la classe : note maximale
            # de cette matière parmi les élèves de
            # la même classe / année / bimestre
            max_classe = self._get_max_classe()
            cle_mat = str(
                matiere.get("subject_nom")
                or matiere.get("matiere")
                or ""
            ).strip().lower()
            max_note = max_classe.get(cle_mat)
            max_txt = (
                str(max_note)
                if max_note is not None
                else ""
            )
            max_item = QTableWidgetItem(max_txt)
            max_item.setFlags(
                max_item.flags() & ~Qt.ItemIsEditable
            )
            self.table_notes.setItem(row, 5, max_item)



        self.table_notes.blockSignals(False)



    def _verifier_note_max(self, item):
        """Refuse une note supérieure à 10 saisie dans le tableau."""
        if item is None or item.column() != 2:
            return
        valeur = self._to_float(item.text())
        if valeur is None or valeur <= 10:
            return
        self.table_notes.blockSignals(True)
        item.setText("")
        total_item = self.table_notes.item(item.row(), 4)
        if total_item:
            total_item.setText("")
        self.table_notes.blockSignals(False)
        QMessageBox.warning(
            self,
            "Note invalide",
            "La note ne peut pas être supérieure à 10",
        )

    def supprimer_notes_selection(self):
        """Vide la note des matières sélectionnées puis enregistre."""
        lignes = sorted({
            i.row() for i in self.table_notes.selectedIndexes()
        })
        if not lignes:
            QMessageBox.warning(
                self,
                "Sélection requise",
                "Sélectionnez une ou plusieurs matières dans le tableau.",
            )
            return

        reponse = QMessageBox.question(
            self,
            "Confirmation",
            f"Supprimer la note de {len(lignes)} matière(s) "
            "sélectionnée(s) ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return

        est_maternelle = self._est_classe_maternelle()
        self.table_notes.blockSignals(True)
        for row in lignes:
            if est_maternelle:
                combo = self.table_notes.cellWidget(row, 2)
                if combo:
                    combo.setCurrentIndex(0)
                continue
            note_item = self.table_notes.item(row, 2)
            if note_item:
                note_item.setText("")
            total_item = self.table_notes.item(row, 4)
            if total_item:
                total_item.setText("")
        self.table_notes.blockSignals(False)

        self.enregistrer_notes()

    def enregistrer_notes(self):
        try:
            return self._enregistrer_notes_interne()
        finally:
            self._max_classe_cle = None
            self._max_classe_cache = {}

    def _enregistrer_notes_interne(self):
        """Enregistre les notes ou les niveaux de développement."""
        self.notes_data = []
        est_maternelle = self._est_classe_maternelle()



        for row in range(self.table_notes.rowCount()):
            matiere_item = self.table_notes.item(row, 0)
            enseignant_item = self.table_notes.item(row, 1)



            matiere = matiere_item.text() if matiere_item else ""
            enseignant = (
                enseignant_item.text() if enseignant_item else ""
            )



            if est_maternelle:
                combo = self.table_notes.cellWidget(row, 2)
                niveau = combo.currentText() if combo else ""



                self.notes_data.append({
                    "matiere": matiere,
                    "enseignant": enseignant,
                    "niveau_developpement": niveau,
                    "note": None,
                    "coefficient": None,
                    "total": None,
                    "bimestre": self.combo_bimestre.currentText(),
                })
                continue



            note_item = self.table_notes.item(row, 2)
            coef_item = self.table_notes.item(row, 3)



            note_val = self._to_float(
                note_item.text() if note_item else ""
            )
            coef_val = self._to_float(
                coef_item.text() if coef_item else ""
            )



            if note_val is not None and note_val > 10:
                self.notes_data = []
                self.table_notes.setCurrentCell(row, 2)
                QMessageBox.warning(
                    self,
                    "Note invalide",
                    "La note ne peut pas être supérieure à 10",
                )
                return

            total = None
            if note_val is not None and coef_val is not None:
                total = round(note_val * coef_val, 2)



            self.notes_data.append({
                "matiere": matiere,
                "enseignant": enseignant,
                "note": note_val,
                "coefficient": coef_val,
                "total": total,
                "bimestre": self.combo_bimestre.currentText(),
            })



        try:
            self.api_client.request(
                "POST",
                f"/api/students/{self.eleve_id}/notes",
                json={
                    "bimestre": self.combo_bimestre.currentText(),
                    "notes": self.notes_data,
                },
                authenticated=True,
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Erreur",
                f"Erreur lors de l'enregistrement : {e}",
            )
            return



        QMessageBox.information(
            self,
            "Succès",
            f"Notes enregistrées pour {self.combo_bimestre.currentText()} "
            f"({len(self.notes_data)} matières).",
        )
            # ========================================================
    # ONGLET 2 : PARAMÉTRAGE D'AFFICHAGE
    # ========================================================
    def create_parametrage_affichage_tab(self):
        tab = QWidget()



        outer_layout = QVBoxLayout(tab)
        outer_layout.setContentsMargins(0, 0, 0, 0)



        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)



        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(12)



        group_entete = QGroupBox("Entête du bulletin")
        form_entete = QGridLayout(group_entete)



        self.input_entete_path = QLineEdit()
        self.input_entete_path.setReadOnly(True)
        self.input_entete_path.setPlaceholderText(
            "Aucune image sélectionnée"
        )



        btn_import_entete = QPushButton("🖼️ Importer l'emblème (JPEG)")
        btn_import_entete.setObjectName("btnEdition")
        btn_import_entete.clicked.connect(self.importer_entete)



        self.entete_preview = QLabel(
            "Aucun emblème sélectionné\n"
            "L'image apparaîtra au centre de l'en-tête du bulletin."
        )
        self.entete_preview.setAlignment(Qt.AlignCenter)
        self.entete_preview.setMinimumHeight(60)
        self.entete_preview.setMaximumHeight(80)
        self.entete_preview.setStyleSheet("""
            QLabel {
                background: white;
                border: 1px dashed #9ca3af;
                padding: 6px;
                color: #64748b;
            }
        """)



        form_entete.addWidget(
            QLabel("Emblème / logo central (JPEG) :"),
            0,
            0,
        )
        form_entete.addWidget(self.input_entete_path, 0, 1)
        form_entete.addWidget(btn_import_entete, 0, 2)
        form_entete.addWidget(self.entete_preview, 1, 0, 1, 3)



        layout.addWidget(group_entete)



        group_eleve = QGroupBox("Informations élève")
        form_eleve = QGridLayout(group_eleve)



        self.input_eleve_bulletin = QLineEdit()
        self.input_eleve_bulletin.setReadOnly(True)



        self.input_date_naissance_bulletin = QLineEdit()
        self.input_date_naissance_bulletin.setReadOnly(True)



        self.input_lieu_naissance_bulletin = QLineEdit()
        self.input_lieu_naissance_bulletin.setReadOnly(True)



        self.input_sexe_bulletin = QLineEdit()
        self.input_sexe_bulletin.setReadOnly(True)



        form_eleve.addWidget(QLabel("Nom et prénom :"), 0, 0)
        form_eleve.addWidget(self.input_eleve_bulletin, 0, 1)



        form_eleve.addWidget(QLabel("Date de naissance :"), 0, 2)
        form_eleve.addWidget(self.input_date_naissance_bulletin, 0, 3)



        form_eleve.addWidget(QLabel("Lieu de naissance :"), 1, 0)
        form_eleve.addWidget(self.input_lieu_naissance_bulletin, 1, 1)



        form_eleve.addWidget(QLabel("Sexe :"), 1, 2)
        form_eleve.addWidget(self.input_sexe_bulletin, 1, 3)



        layout.addWidget(group_eleve)



        group_etab = QGroupBox("Établissement")
        form_etab = QGridLayout(group_etab)



        self.input_cipr = QLineEdit("Moroni")
        self.input_etablissement = QLineEdit("ENOUMECO")



        self.input_nis = QLineEdit()
        self.input_nis.setPlaceholderText("Facultatif")



        self.input_code = QLineEdit()
        self.input_code.setPlaceholderText("Facultatif")



        self.input_chef_etablissement = QLineEdit("ALI MNAMDJI")



        form_etab.addWidget(QLabel("CIPR :"), 0, 0)
        form_etab.addWidget(self.input_cipr, 0, 1)



        form_etab.addWidget(QLabel("Établissement :"), 0, 2)
        form_etab.addWidget(self.input_etablissement, 0, 3)



        form_etab.addWidget(QLabel("NIS :"), 1, 0)
        form_etab.addWidget(self.input_nis, 1, 1)



        form_etab.addWidget(QLabel("Matricule :"), 1, 2)
        form_etab.addWidget(self.input_code, 1, 3)



        form_etab.addWidget(QLabel("Chef d'établissement :"), 2, 0)
        form_etab.addWidget(
            self.input_chef_etablissement,
            2,
            1,
            1,
            3,
        )



        layout.addWidget(group_etab)



        group_classe = QGroupBox("Classe et période")
        form_classe = QGridLayout(group_classe)



        self.input_classe_bulletin = QLineEdit()
        self.input_classe_bulletin.setReadOnly(True)



        self.input_annee_bulletin = QLineEdit()
        self.input_annee_bulletin.setReadOnly(True)



        self.combo_bimestre_bulletin = QComboBox()
        self.combo_bimestre_bulletin.addItems([
            "Bimestre 1",
            "Bimestre 2",
            "Bimestre 3",
            "Bimestre 4",
            "Bimestre 5",
        ])



        self.input_effectif = QLineEdit()
        self.input_effectif.setPlaceholderText("Ex : 25")



        self.input_rang = QLineEdit()
        self.input_rang.setPlaceholderText("Ex : 3")



        form_classe.addWidget(QLabel("Classe :"), 0, 0)
        form_classe.addWidget(self.input_classe_bulletin, 0, 1)



        form_classe.addWidget(QLabel("Année scolaire :"), 0, 2)
        form_classe.addWidget(self.input_annee_bulletin, 0, 3)



        form_classe.addWidget(QLabel("Bimestre :"), 1, 0)
        form_classe.addWidget(self.combo_bimestre_bulletin, 1, 1)



        form_classe.addWidget(QLabel("Effectif :"), 1, 2)
        form_classe.addWidget(self.input_effectif, 1, 3)



        form_classe.addWidget(QLabel("Rang de l'élève :"), 2, 0)
        form_classe.addWidget(self.input_rang, 2, 1, 1, 3)



        layout.addWidget(group_classe)



        self.group_comportement = QGroupBox("Comportement et appréciation")
        form_comportement = QGridLayout(self.group_comportement)



        self.input_absences = QLineEdit()
        self.input_absences.setPlaceholderText("Ex : 2")



        self.combo_conduite = QComboBox()
        self.combo_conduite.addItems(["Bonne", "Mauvaise"])



        self.checkbox_avertissement = QCheckBox("Avertissements")
        self.checkbox_encouragement = QCheckBox("Encouragements")
        self.checkbox_felicitations = QCheckBox("Félicitations")



        appreciations_layout = QHBoxLayout()
        appreciations_layout.addWidget(self.checkbox_avertissement)
        appreciations_layout.addWidget(self.checkbox_encouragement)
        appreciations_layout.addWidget(self.checkbox_felicitations)
        appreciations_layout.addStretch()



        form_comportement.addWidget(QLabel("Absences :"), 0, 0)
        form_comportement.addWidget(self.input_absences, 0, 1)



        form_comportement.addWidget(QLabel("Conduite :"), 0, 2)
        form_comportement.addWidget(self.combo_conduite, 0, 3)



        form_comportement.addWidget(
            QLabel("Appréciation du conseil :"),
            1,
            0,
        )
        form_comportement.addLayout(
            appreciations_layout,
            1,
            1,
            1,
            3,
        )



        self.input_observations_conseil = QComboBox()
        self.input_observations_conseil.view().setMinimumWidth(700)
        self.input_observations_conseil.currentTextChanged.connect(
            self.input_observations_conseil.setToolTip
        )
        for _case in (
            self.checkbox_felicitations,
            self.checkbox_encouragement,
            self.checkbox_avertissement,
        ):
            _case.toggled.connect(self._maj_observations_conseil)
        self._maj_observations_conseil()



        form_comportement.addWidget(
            QLabel("Observations du conseil :"),
            2,
            0,
        )
        form_comportement.addWidget(
            self.input_observations_conseil,
            2,
            1,
            1,
            3,
        )



        layout.addWidget(self.group_comportement)



        # ----------------------------------------------------
        # ASSIDUITÉ : affichage dynamique selon le type de classe
        # ----------------------------------------------------
        group_assiduite = QGroupBox("Assiduité")
        form_assiduite = QGridLayout(group_assiduite)



        valeurs_assiduite = [str(i) for i in range(0, 31)]



        # Section MATERNELLE : Absences + Présences possibles
        self.group_assiduite_maternelle = QWidget()
        form_mat = QGridLayout(self.group_assiduite_maternelle)



        self.combo_absences_maternelle = QComboBox()
        self.combo_absences_maternelle.setEditable(True)
        self.combo_absences_maternelle.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo_absences_maternelle.addItem("")  # Vide par défaut
        self.combo_absences_maternelle.addItems(valeurs_assiduite)



        self.combo_presences_maternelle = QComboBox()
        self.combo_presences_maternelle.setEditable(True)
        self.combo_presences_maternelle.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo_presences_maternelle.addItem("")  # Vide par défaut
        self.combo_presences_maternelle.addItems(valeurs_assiduite)



        form_mat.addWidget(QLabel("Absences :"), 0, 0)
        form_mat.addWidget(self.combo_absences_maternelle, 0, 1)



        form_mat.addWidget(QLabel("Présences possibles :"), 1, 0)
        form_mat.addWidget(self.combo_presences_maternelle, 1, 1)



        # Section PRIMAIRE : Présences possibles uniquement
        self.group_assiduite_primaire = QWidget()
        form_pri = QGridLayout(self.group_assiduite_primaire)



        self.combo_presences_primaire = QComboBox()
        self.combo_presences_primaire.setEditable(True)
        self.combo_presences_primaire.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.combo_presences_primaire.addItem("")  # Vide par défaut
        self.combo_presences_primaire.addItems(valeurs_assiduite)



        form_pri.addWidget(QLabel("Présences possibles :"), 0, 0)
        form_pri.addWidget(self.combo_presences_primaire, 0, 1)



        form_assiduite.addWidget(self.group_assiduite_maternelle, 0, 0)
        form_assiduite.addWidget(self.group_assiduite_primaire, 0, 1)



        layout.addWidget(group_assiduite)





        btn_sync = QPushButton(
            "🔄 Synchroniser le bimestre avec l'onglet Édition"
        )
        btn_sync.setObjectName("btnParametrage")
        btn_sync.clicked.connect(self.synchroniser_bimestre)



        layout.addWidget(btn_sync)
        layout.addStretch()



        scroll.setWidget(container)
        outer_layout.addWidget(scroll)



        return tab
    
    def importer_entete(self):
        """Importe l'emblème central au format JPEG."""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Importer l'emblème du bulletin",
            "",
            "Images JPEG (*.jpg *.jpeg)",
        )



        if not file_path:
            return



        self.entete_path = file_path
        self.input_entete_path.setText(file_path)



        pixmap = QPixmap(file_path)



        if pixmap.isNull():
            self.entete_preview.setText(
                "Impossible de prévisualiser cette image."
            )
            return



        self.entete_preview.setPixmap(
            pixmap.scaled(
                105,
                105,
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
        )



        self.entete_preview.setToolTip(
            "L'emblème sera centré dans l'en-tête du bulletin."
        )



    def _synchroniser_bimestre_sans_message(self):
        if hasattr(self, "combo_bimestre_bulletin"):
            self.combo_bimestre_bulletin.setCurrentText(
                self.combo_bimestre.currentText()
            )



    def synchroniser_bimestre(self):
        """Synchronise le bimestre entre les deux onglets."""
        self._synchroniser_bimestre_sans_message()



        QMessageBox.information(
            self,
            "Synchronisation",
            f"Bimestre synchronisé : {self.combo_bimestre.currentText()}",
        )



    # ========================================================
    # ONGLET 3 : APERÇU
    # ========================================================
    def create_apercu_tab(self):
        """Crée l'onglet d'aperçu du bulletin A4 portrait."""
        tab = QWidget()



        layout = QVBoxLayout(tab)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)



        self.apercu_label = QTextBrowser()
        self.apercu_label.setOpenExternalLinks(False)
        self.apercu_label.setReadOnly(True)
        self.apercu_label.setMinimumWidth(760)
        self.apercu_label.setStyleSheet("""
            QTextBrowser {
                background-color: white;
                border: 1px solid #d1d5db;
                border-radius: 8px;
                padding: 12px;
            }
        """)



        layout.addWidget(self.apercu_label, 1)



        btn_layout = QHBoxLayout()



        btn_apercu = QPushButton("🔄 Générer l'aperçu")
        btn_apercu.setObjectName("btnParametrage")
        btn_apercu.clicked.connect(self.generer_apercu)



        btn_imprimer = QPushButton("🖨️ Imprimer")
        btn_imprimer.setObjectName("btnImpression")
        btn_imprimer.clicked.connect(self.imprimer_bulletin)



        btn_pdf = QPushButton("📄 Exporter en PDF")
        btn_pdf.setObjectName("btnEdition")
        btn_pdf.clicked.connect(self.exporter_pdf)



        btn_layout.addWidget(btn_apercu)
        btn_layout.addWidget(btn_imprimer)
        btn_layout.addWidget(btn_pdf)
        btn_layout.addStretch()



        layout.addLayout(btn_layout)



        return tab



    # ========================================================
    # RÈGLES D'APPRECIATION
    # ========================================================
    def _charger_regles_evaluation(self):
        """Charge les règles d'évaluation de la classe de l'élève."""
        self.evaluation_rules = []

        classe_id = self._get_classe_id()
        pass

        if not classe_id:
            pass
            return

        try:
            from services.evaluation_service import EvaluationService

            evaluation_service = EvaluationService(self.api_client)
            self.evaluation_rules = (
                evaluation_service.get_class_evaluation_rules(
                    classe_id=int(classe_id)
                )
            )
            pass
            for rule in self.evaluation_rules:
                pass

        except Exception as error:
            pass
            self.evaluation_rules = []



    def _get_appreciation_for_niveau(self, niveau):
        """Retourne l'appréciation correspondant à un niveau A/B/C/E."""
        if not niveau:
            return ""


        niveau_normalise = str(niveau).strip().upper()


        for rule in self.evaluation_rules:
            if not isinstance(rule, dict):
                continue


            code = str(rule.get("code", "") or "").strip().upper()
            appreciation = str(
                rule.get("appreciation", "") or ""
            ).strip()


            if code and code == niveau_normalise and appreciation:
                return appreciation


        return ""


    def _texte_vertical(self, texte, couleur="#173c6d", fond="#e8f1fb"):
        """Retourne le texte affiché verticalement en HTML."""
        from html import escape


        texte = str(texte or "").strip()


        if not texte:
            return ""


        import hashlib
        import tempfile


        from PySide6.QtCore import QRect, Qt
        from PySide6.QtGui import (
            QColor,
            QFont,
            QFontMetrics,
            QImage,
            QPainter,
        )


        dossier = (
            Path(tempfile.gettempdir())
            / "enoumeco_descriptions"
        )
        dossier.mkdir(exist_ok=True)


        cle = hashlib.md5(f"{texte}|2l9pt|italic|{couleur}|{fond}|8pt".encode("utf-8")).hexdigest()
        chemin = dossier / f"description_{cle}.png"


        police = QFont("Arial", 8, QFont.Weight.Bold)
        police.setItalic(True)
        mesures = QFontMetrics(police)


        mots = texte.split()
        if len(mots) >= 2:
            meilleur = None
            for i in range(1, len(mots)):
                ligne1 = " ".join(mots[:i])
                ligne2 = " ".join(mots[i:])
                ecart = abs(
                    mesures.horizontalAdvance(ligne1)
                    - mesures.horizontalAdvance(ligne2)
                )
                if meilleur is None or ecart < meilleur[0]:
                    meilleur = (ecart, ligne1, ligne2)
            ligne1 = meilleur[1]
            ligne2 = meilleur[2]
        else:
            ligne1 = texte
            ligne2 = ""


        largeur_texte = max(
            mesures.horizontalAdvance(ligne1),
            mesures.horizontalAdvance(ligne2),
        ) + 8
        hauteur_texte = mesures.height() * 2 + 6


        if not chemin.exists():
            image = QImage(
                hauteur_texte,
                largeur_texte,
                QImage.Format.Format_ARGB32,
            )
            image.fill(
                QColor(fond) if fond
                else Qt.GlobalColor.transparent
            )


            painter = QPainter(image)
            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )
            painter.setPen(QColor(couleur))
            painter.setFont(police)


            painter.translate(0, largeur_texte)
            painter.rotate(-90)


            demi_hauteur = hauteur_texte // 2


            painter.drawText(
                QRect(
                    0,
                    0,
                    largeur_texte,
                    demi_hauteur,
                ),
                Qt.AlignmentFlag.AlignCenter,
                ligne1,
            )
            painter.drawText(
                QRect(
                    0,
                    demi_hauteur,
                    largeur_texte,
                    demi_hauteur,
                ),
                Qt.AlignmentFlag.AlignCenter,
                ligne2,
            )
            painter.end()


            image.save(str(chemin), "PNG")


        uri = chemin.resolve().as_uri()


        return (
            f'<img src="{html_escape(uri, quote=True)}" '
            f'width="{hauteur_texte}" '
            f'height="{largeur_texte}"/>'
        )


    def _get_appreciation_for_note(self, note):
        """Appréciation selon les règles, testée sur /10 puis /20."""
        pass
        if note is None:
            return ""

        for cible in (note, note * 2):
            candidates = []
            for rule in self.evaluation_rules:
                if not isinstance(rule, dict):
                    continue
                note_min = self._to_float(rule.get("note_min"))
                note_max = self._to_float(rule.get("note_max"))
                appreciation = str(
                    rule.get("appreciation", "") or ""
                ).strip()
                if note_min is None or note_max is None:
                    continue
                if not appreciation:
                    continue
                if note_min <= cible <= note_max:
                    candidates.append(
                        (abs(note_max - note_min), appreciation)
                    )
            if candidates:
                candidates.sort(key=lambda item: item[0])
                pass
                return candidates[0][1]

        pass
        return ""



    # ========================================================
    # BULLETIN HTML
    # ========================================================
    def _calculer_moyenne_annuelle(self):
        """Moyenne annuelle du Bimestre 5 :
        MAB5 = (MPB1 + MPB2 + MPB3 + MPB4 + MPB5) / 5
        """
        if not self.eleve_id:
            return None

        moyennes = []
        for n in range(1, 6):
            bimestre = f"Bimestre {n}"
            try:
                r = self.api_client.request(
                    "GET",
                    f"/api/students/{self.eleve_id}/notes"
                    f"?bimestre={bimestre}",
                    authenticated=True,
                )
            except Exception:
                continue

            if isinstance(r, list):
                notes = r
            elif isinstance(r, dict):
                notes = r.get("notes") or r.get("data") or []
            else:
                notes = []

            total_general = 0.0
            total_coefficients = 0.0
            for item in notes:
                try:
                    note = item.get("note")
                    coef = item.get("coefficient")
                    if note is None or coef is None:
                        continue
                    note = float(note)
                    coef = float(coef)
                except (TypeError, ValueError):
                    continue
                total_general += note * coef
                total_coefficients += coef

            if total_coefficients > 0:
                moyennes.append(
                    total_general / total_coefficients
                )

        if len(moyennes) < 5:
            return None

        return round(sum(moyennes) / 5, 2)

    def generer_apercu(self):
        """Génère le bulletin et applique les dimensions natives Qt."""
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QTextCursor, QTextLength
        from PySide6.QtGui import QImage, QTextTable



        if not self.eleve_id:
            QMessageBox.warning(
                self,
                "Aucun élève",
                "Veuillez d'abord sélectionner un élève.",
            )
            return False



        if not hasattr(self.apercu_label, "document"):
            QMessageBox.warning(
                self,
                "Composant d'aperçu incompatible",
                "L'aperçu doit utiliser QTextBrowser et non QLabel.",
            )
            return False



        def h(value):
            return html_escape(
                str(value if value is not None else ""),
                quote=True,
            )



        eleve_nom = (
            self.input_eleve_bulletin.text().strip()
            or f"{self.eleve_nom} {self.eleve_prenom}".strip()
        )



        classe = self.input_classe_bulletin.text().strip()
        annee = self.input_annee_bulletin.text().strip()
        bimestre = self.combo_bimestre_bulletin.currentText().strip()



        cipr = self.input_cipr.text().strip()
        etablissement = self.input_etablissement.text().strip()
        nis = self.input_nis.text().strip()
        matricule = str(
            self.student_data.get("matricule") or ""
        )
        code = self.input_code.text().strip()



        effectif = self.input_effectif.text().strip()
        rang = self.input_rang.text().strip()
        absences = (
            self.combo_absences_maternelle.currentText().strip()
            if self._est_classe_maternelle()
            and self.combo_absences_maternelle.currentText().strip()
            else self.input_absences.text().strip()
        )
        rang_html = self._format_rang_eleve(rang, effectif)

        presence_possible = (
            self.combo_presences_maternelle.currentText().strip()
            if self._est_classe_maternelle()
            else self.combo_presences_primaire.currentText().strip()
        )



        conduite = self.combo_conduite.currentText().strip()
        chef = self.input_chef_etablissement.text().strip()



        date_naissance = self.input_date_naissance_bulletin.text().strip()
        lieu_naissance = self.input_lieu_naissance_bulletin.text().strip()
        sexe = self.input_sexe_bulletin.text().strip()



        avertissement = (
            "☑" if self.checkbox_avertissement.isChecked() else "☐"
        )
        encouragement = (
            "☑" if self.checkbox_encouragement.isChecked() else "☐"
        )
        felicitations = (
            "☑" if self.checkbox_felicitations.isChecked() else "☐"
        )



        observations_conseil = (
            self.input_observations_conseil.currentText().strip()
        )

        # Infos saisies depuis le mobile (repli si champs vides)
        try:
            _inf = self._infos_bulletin_serveur()
        except Exception:
            _inf = {}
        if not absences and _inf.get("absences"):
            absences = str(_inf["absences"]).strip()
        if not presence_possible and _inf.get("presences_possibles"):
            presence_possible = str(_inf["presences_possibles"]).strip()
        if not observations_conseil and _inf.get("observations_conseil"):
            observations_conseil = str(_inf["observations_conseil"]).strip()
        if not (
            self.checkbox_avertissement.isChecked()
            or self.checkbox_encouragement.isChecked()
            or self.checkbox_felicitations.isChecked()
        ):
            if _inf.get("avertissement"):
                avertissement = "☑"
            if _inf.get("encouragement"):
                encouragement = "☑"
            if _inf.get("felicitations"):
                felicitations = "☑"



        # LOGO_PAR_DEFAUT
        emblem_html = " "
        logo_path = ""



        if self.entete_path:
            pixmap = QPixmap(self.entete_path)



            if not pixmap.isNull():
                logo_path = self.entete_path



        if not logo_path:
            logo_par_defaut = (
                Path(__file__).resolve().parents[1]
                / "assets"
                / "images"
                / "Emblème.jpg"
            )



            pixmap_par_defaut = QPixmap(str(logo_par_defaut))



            if not pixmap_par_defaut.isNull():
                logo_path = str(logo_par_defaut)



        if logo_path:
            pixmap = QPixmap(logo_path)



            if not pixmap.isNull():
                image_uri = Path(logo_path).resolve().as_uri()
                scale = min(
                    80.0 / pixmap.width(),
                    80.0 / pixmap.height(),
                )
                image_width = max(1, round(pixmap.width() * scale))
                image_height = max(1, round(pixmap.height() * scale))



                emblem_html = (
                    f'<img src="{h(image_uri)}" '
                    f'width="{image_width}" height="{image_height}"/>'
                )
        # FIN_LOGO_PAR_DEFAUT



        est_maternelle = self._est_classe_maternelle()



        if est_maternelle:
            self._charger_regles_evaluation()


            html = self._construire_html_maternelle(
                h=h,
                eleve_nom=eleve_nom,
                classe=classe,
                annee=annee,
                bimestre=bimestre,
                cipr=cipr,
                etablissement=etablissement,
                nis=nis,
                code=code,
                matricule=matricule,
                effectif=effectif,
                rang_html=rang_html,
                absences=absences,
                presence_possible=presence_possible,
                date_naissance=date_naissance,
                lieu_naissance=lieu_naissance,
                sexe=sexe,
                emblem_html=emblem_html,
                chef=chef,
            )
        else:
            self._charger_regles_evaluation()



            lignes_notes = []
            total_coefficients = 0.0
            total_general = 0.0
            max_classe = self._get_max_classe()


            descriptions_list = [
                self.matieres_descriptions.get(
                    self._table_text(r, 0).strip(), ""
                )
                for r in range(self.table_notes.rowCount())
            ]


            row_spans = []
            i = 0
            n = len(descriptions_list)
            while i < n:
                j = i
                while (
                    j + 1 < n
                    and descriptions_list[j + 1] == descriptions_list[i]
                ):
                    j += 1
                for k in range(i, j + 1):
                    row_spans.append(
                        (j - i + 1) if k == i else 0
                    )
                i = j + 1



            for row in range(self.table_notes.rowCount()):
                matiere = self._table_text(row, 0)
                enseignant = self._table_text(row, 1)
                note_txt = self._table_text(row, 2)
                coefficient_txt = self._table_text(row, 3)

                # Masquer le coefficient si la note /10 est vide
                if self._to_float(note_txt) is None:
                    coefficient_txt = ""



                note_val = self._to_float(note_txt)
                coefficient_val = self._to_float(coefficient_txt)



                total_val = None
                if (
                    note_val is not None
                    and coefficient_val is not None
                ):
                    total_val = round(
                        note_val * coefficient_val,
                        2,
                    )



                total_txt = self._format_number(total_val)



                if (
                    note_val is not None
                    and coefficient_val is not None
                    and coefficient_val > 0
                ):
                    total_coefficients += coefficient_val
                    total_general += total_val



                nom_seul = (
                    enseignant.split(" ")[0]
                    if enseignant
                    else ""
                )
                enseignant_html = (
                    "<br/><i style='font-size:5pt;'>"
                    f"{h(enseignant)}</i>"
                    if enseignant
                    else ""
                )



                appreciation = self._get_appreciation_for_note(
                    note_val
                )



                span = (
                    row_spans[row]
                    if row < len(row_spans)
                    else 0
                )


                description = self.matieres_descriptions.get(
                    str(matiere).strip(), ""
                )


                cellule_description = (
                    f'<td rowspan="{span}" align="right" '
                    f'valign="middle" '
                    f'style="border-left:none; background-color:#4B5563;">'
                    f'{self._texte_vertical(description, couleur="#ffffff", fond=None)}</td>'
                    if span > 0
                    else ""
                )



                max_val = max_classe.get(
                    str(matiere).strip().lower()
                )
                if max_val is not None:
                    max_txt = self._format_number(
                        max_val
                    )
                else:
                    max_txt = "—"

                lignes_notes.append(
                    "<tr>"
                    f"{cellule_description}"
                    f'<td align="left" valign="middle" '
                    f'<td align="left" valign="middle" '
                    f'style="border-left:none;">'
                    f'<b>{h(matiere)}</b>'
                    f"{enseignant_html}</td>"
                    f'<td align="center" valign="middle">{h(note_txt)}</td>'
                    f'<td align="center" valign="middle">{h(coefficient_txt)}</td>'
                    f'<td align="center" valign="middle">{h(total_txt)}</td>'
                    f'<td align="center" valign="middle">{h(max_txt)}</td>'
                    f'<td align="center" valign="middle">{h(appreciation)}</td>'
                    "</tr>"
                )



            if not lignes_notes:
                lignes_notes.append(
                    '<tr><td colspan="7" align="center">'
                    "Aucune matière chargée.<br/>"
                    "Utilisez « Recharger les matières » "
                    "dans l’onglet Édition des notes."
                    "</td></tr>"
                )



            moyenne = (
                round(total_general / total_coefficients, 2)
                if total_coefficients > 0
                else None
            )



            moyenne_txt = (
                f"{self._format_number(moyenne)}/10"
                if moyenne is not None
                else ""
            )

            # Moyenne annuelle : uniquement pour le Bimestre 5
            # Valeur calculee par le serveur (MAB5 = moyenne des 5 MPB)
            mab5_txt = ""
            if self.combo_bimestre.currentText() == "Bimestre 5":
                mab5 = None
                try:
                    annee_id = self.student_data.get("school_year_id")
                    rep = self.api_client.request(
                        "GET",
                        f"/api/students/{self.eleve_id}/bulletin"
                        f"?school_year_id={annee_id}",
                        authenticated=True,
                    )
                    mab5 = rep.get("moyenne_annuelle")
                except Exception:
                    mab5 = None
                # Secours : calcul local si l API ne renvoie rien
                if mab5 is None:
                    mab5 = self._calculer_moyenne_annuelle()
                if mab5 is not None:
                    mab5_txt = f"{self._format_number(mab5)}/10"



            total_coefficients_txt = (
                self._format_number(total_coefficients)
                if total_coefficients > 0
                else ""
            )
            total_general_txt = (
                self._format_number(total_general)
                if total_coefficients > 0
                else ""
            )



            html = f"""
<html>
<head>
<meta charset="utf-8"/>
<style>
    body {{
        font-family: Arial, sans-serif;
        font-size: 9pt;
        color: #173c6d;
    }}
    p {{
        margin-top: 0;
        margin-bottom: 2px;
    }}
    td {{
        vertical-align: top;
    }}
    .notes td, .notes th {{
        border: none;
    }}
    .notes th {{
        background-color: #e8f1fb;
        font-size: 8.5pt;
    }}
    .notes td {{
        font-size: 8.5pt;
    }}
</style>
</head>
<body>



<table cellspacing="0" cellpadding="4" border="0">
<tr>
    <td align="center">
        <p style="font-size:14pt;">
            <b>UNION DES COMORES</b>
        </p>
        <p><i>Unité - Solidarité - Développement</i></p>
        <p style="font-size:8pt;">
            <b>
                Ministère de l’Éducation Nationale,
                de l’Enseignement, de la Recherche Scientifique,
                de la Formation et de l’Insertion Professionnelle
            </b>
        </p>
    </td>
    <td align="center">{emblem_html}</td>
    <td align="center" dir="rtl">
        <p style="font-size:14pt;">
            <b>جمهورية القمر المتحدة</b>
        </p>
        <p>وحدة - تضامن - تنمية</p>
        <p style="font-size:8pt;">
            <b>
                وزارة التربية الوطنية والتعليم والبحث العلمي
                والتكوين والإدماج المهني
            </b>
        </p>
    </td>
</tr>
</table>



<p align="center" style="font-size:20pt; margin-top:8px;">
    <b>BULLETIN DE NOTES</b>
</p>



<table cellspacing="0" cellpadding="5" border="0">
<tr>
    <td align="left">
        <p><b>Nom &amp; prénom :</b> <i>{h(eleve_nom)}</i></p>
        <p><b>NIS :</b> <i>{h(nis)}</i></p>
        <p><b>Date de naissance :</b> <i>{h(date_naissance)}</i></p>
        <p><b>Lieu de naissance :</b> <i>{h(lieu_naissance)}</i></p>
        <p><b>Sexe :</b> <i>{h(sexe)}</i></p>
    </td>



    <td align="left">
        <p><b>CIPR :</b> <i>{h(cipr)}</i></p>
        <p><b>Établissement :</b> <i>{h(etablissement)}</i></p>
        <p><b>Matricule :</b> <i>{h(matricule)}</i></p>
        <p><b>Rang :</b> <i>{rang_html}</i></p>
        <p><b>Présence possible :</b> <i>{h(presence_possible)}</i></p>
    </td>



    <td align="left">
        <p><b>Année scolaire :</b> <i>{h(annee)}</i></p>
        <p><b>Bimestre :</b> <i>{h(bimestre)}</i></p>
        <p><b>Absences :</b> <i>{h(absences)}</i></p>
        <p><b>Classe :</b> <i>{h(classe)}</i></p>
        <p><b>Effectif :</b> <i>{h(effectif)}</i></p>
    </td>
</tr>
</table>



<p style="margin-bottom:3px;"></p>



<table class="notes" cellspacing="0" cellpadding="5" border="0">
<tr>
    <th style="background-color:#4B5563;"></th>
    <th style="border-left:none; font-size:11pt;">Disciplines</th>
    <th>Notes/10</th>
    <th>COEFF</th>
    <th>Total</th>
    <th>Moyenne de<br/>la classe</th>
    <th>APPRÉCIATIONS ET SIGNATURES DES ENSEIGNANTS</th>
</tr>



{''.join(lignes_notes)}



<tr>
    <td colspan="3"><b>TOTAL</b></td>
    <td align="center"><b>{h(total_coefficients_txt)}</b></td>
    <td align="center"><b>{h(total_general_txt)}</b></td>
    <td align="center">—</td>
    <td align="center"><b>Conduite :</b> {h(conduite)}</td>
</tr>



<tr>
    <td colspan="4"><b>Moyenne de la période</b></td>
    <td colspan="2" align="center"><b>{h(moyenne_txt)}</b></td>
    <td rowspan="4" align="center">
        <p align="center">Le chef de l’établissement</p>
        <p align="center"><b>{h(chef)}</b></p>
        <br/><br/>
        <p align="center">Signature et cachet</p>
        <br/><br/>
    </td>
</tr>



<tr>
    <td colspan="4"><b>Moyenne annuelle</b></td>
    <td colspan="2" align="center"><b>{h(mab5_txt)}</b></td>
</tr>



<tr>
    <td colspan="6" align="center">
        <b>APPRÉCIATIONS DU CONSEIL</b>
    </td>
</tr>



<tr>
    <td colspan="6">
        {avertissement} Avertissements
        &nbsp;&nbsp;
        {encouragement} Encouragements
        &nbsp;&nbsp;
        {felicitations} Félicitations
        <br/><br/>
        <b>Observations :</b>
        <br/>
        {h(observations_conseil)}
        <br/><br/>
    </td>
</tr>
</table>



</body>
</html>
"""



        # QR_CODE_ELEVE
        import io
        import json
        import qrcode



        informations_qr = {
            "id_eleve": str(self.eleve_id),
            "nom_prenom": eleve_nom,
            "nis": nis,
            "classe": classe,
            "annee_scolaire": annee,
            "bimestre": bimestre,
            "etablissement": etablissement,
        }



        contenu_qr = json.dumps(
            informations_qr,
            ensure_ascii=False,
            separators=(",", ":"),
        )



        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=4,
        )
        qr.add_data(contenu_qr)
        qr.make(fit=True)



        image_qr = qr.make_image(
            fill_color="black",
            back_color="white",
        )



        buffer_qr = io.BytesIO()
        image_qr.save(buffer_qr, format="PNG")



        image_qt_qr = QImage.fromData(
            buffer_qr.getvalue(),
            "PNG",
        )



        if image_qt_qr.isNull():
            QMessageBox.warning(
                self,
                "QR code",
                "Impossible de générer l'image du QR code.",
            )
            return False



        qr_url = QUrl("bulletin-resource:/eleve-qrcode.png")



        debut_identite = html.find("<b>Nom &amp; prénom :</b>")



        if debut_identite == -1:
            QMessageBox.warning(
                self,
                "QR code",
                "Le tableau d'identité n'a pas été trouvé.",
            )
            return False



        position_effectif = html.find(
            "<b>Effectif :</b>",
            debut_identite,
        )



        fin_cellule_droite = html.find(
            "</td>",
            position_effectif,
        ) if position_effectif != -1 else -1



        if fin_cellule_droite == -1:
            QMessageBox.warning(
                self,
                "QR code",
                "La cellule droite du bulletin n'a pas été trouvée.",
            )
            return False



        debut_cellule_droite = html.rfind(
            "<td",
            debut_identite,
            position_effectif,
        )



        fin_balise_cellule = html.find(
            ">",
            debut_cellule_droite,
        )



        if debut_cellule_droite == -1 or fin_balise_cellule == -1:
            QMessageBox.warning(
                self,
                "QR code",
                "Impossible de trouver la cellule droite.",
            )
            return False



        texte_droite = html[
            fin_balise_cellule + 1:fin_cellule_droite
        ]



        position_absences = texte_droite.find("<b>Année scolaire :</b>")



        if position_absences == -1:
            QMessageBox.warning(
                self,
                "QR code",
                "Le texte Absences n'a pas ete trouve.",
            )
            return False



        debut_paragraphe_absences = texte_droite.rfind(
            "<p",
            0,
            position_absences,
        )



        if debut_paragraphe_absences == -1:
            QMessageBox.warning(
                self,
                "QR code",
                "Le paragraphe Absences n'a pas ete trouve.",
            )
            return False



        informations_superieures = texte_droite[
            :debut_paragraphe_absences
        ]


        import re as _re
        informations_superieures = _re.sub(
            r'<p[^>]*>\s*(?:&nbsp;)?\s*</p>',
            '',
            informations_superieures,
        )



        informations_inferieures = texte_droite[
            debut_paragraphe_absences:
        ]



        qr_html = (
            informations_superieures
            + '<table cellspacing="0" cellpadding="0" border="0">'
            '<tr>'
            '<td valign="top" align="left" width="60%">'
            + informations_inferieures
            + '</td>'
            '<td valign="top" align="right" width="40%">'
            '<img src="bulletin-resource:/eleve-qrcode.png" '
            'style="vertical-align: top;" '
            'width="96" height="96"/>'
            '</td>'
            '</tr>'
            '</table>'
        )



        html = (
            html[:fin_balise_cellule + 1]
            + qr_html
            + html[fin_cellule_droite:]
        )



        # HTML brut pour l'aperçu multi-bulletins (QR en data URI)
        import base64
        qr_data_uri = (
            "data:image/png;base64,"
            + base64.b64encode(buffer_qr.getvalue()).decode("ascii")
        )
        self._dernier_html_apercu = html.replace(
            "bulletin-resource:/eleve-qrcode.png",
            qr_data_uri,
        )

        self.apercu_label.setHtml(html)
        document = self.apercu_label.document()



        document.addResource(
            QTextDocument.ResourceType.ImageResource,
            qr_url,
            image_qt_qr,
        )
        document.markContentsDirty(
            0,
            document.characterCount(),
        )



        document.setDocumentMargin(0)



        if est_maternelle:
            from PySide6.QtGui import QTextTable



            def tables_racine(frame):
                resultat = []
                for enfant in frame.childFrames():
                    if isinstance(enfant, QTextTable):
                        resultat.append(enfant)
                    resultat.extend(tables_racine(enfant))
                return resultat



            toutes_tables = tables_racine(document.rootFrame())


            tables_racines = [
                table
                for table in toutes_tables
                if table.parentFrame() == document.rootFrame()
            ]



            # En-tête et identité : aucun cadrillage.
            for table in tables_racines[:2]:
                fmt = table.format()
                fmt.setBorder(0)
                fmt.setCellSpacing(0)
                fmt.setCellPadding(4)
                fmt.setWidth(
                    QTextLength(
                        QTextLength.Type.PercentageLength,
                        100,
                    )
                )
                table.setFormat(fmt)



            # Tableaux du bas : mêmes largeurs, collés,
            # sur toute la largeur de la page.
            if len(tables_racines) >= 5:
                table_matieres = tables_racines[2]
                table_bilan = tables_racines[3]
                table_signature = tables_racines[4]



                configurations = [
                    (table_matieres, [8, 39, 19, 34]),
                    (table_bilan, [47, 19, 34]),
                    (table_signature, [100]),
                ]



                for table, largeurs in configurations:
                    fmt = table.format()
                    fmt.setWidth(
                        QTextLength(
                            QTextLength.Type.PercentageLength,
                            100,
                        )
                    )
                    fmt.setColumnWidthConstraints([
                        QTextLength(
                            QTextLength.Type.PercentageLength,
                            largeur,
                        )
                        for largeur in largeurs
                    ])
                    fmt.setBorderCollapse(True)
                    fmt.setBorder(96.0 / 72.0)
                    fmt.setCellSpacing(0)
                    fmt.setCellPadding(4)
                    fmt.setTopMargin(0)
                    fmt.setBottomMargin(0)
                    fmt.setLeftMargin(0)
                    fmt.setRightMargin(0)
                    table.setFormat(fmt)



            from PySide6.QtGui import QTextCharFormat


            titre_cursor = document.find("BULLETIN DE NOTES")


            if not titre_cursor.isNull():
                titre_format = QTextCharFormat()
                titre_format.setFontPointSize(18.0)
                titre_format.setFontWeight(QFont.Weight.Bold)
                titre_cursor.mergeCharFormat(titre_format)


                titre_bloc = titre_cursor.blockFormat()
                titre_bloc.setAlignment(
                    Qt.AlignmentFlag.AlignHCenter
                )
                titre_cursor.mergeBlockFormat(titre_bloc)


            self.apercu_label.viewport().update()
            return True



        def tables_du_document(frame):
            result = []
            for child in frame.childFrames():
                if isinstance(child, QTextTable):
                    result.append(child)
                result.extend(tables_du_document(child))
            return result



        toutes_tables = tables_du_document(document.rootFrame())



        tables = [
            table
            for table in toutes_tables
            if table.parentFrame() == document.rootFrame()
        ]



        for table in toutes_tables:
            if table.columns() == 2:
                fmt_qr = table.format()
                fmt_qr.setWidth(
                    QTextLength(
                        QTextLength.Type.PercentageLength,
                        100,
                    )
                )
                fmt_qr.setColumnWidthConstraints([
                    QTextLength(
                        QTextLength.Type.PercentageLength,
                        60,
                    ),
                    QTextLength(
                        QTextLength.Type.PercentageLength,
                        40,
                    ),
                ])
                fmt_qr.setBorder(0)
                fmt_qr.setCellSpacing(0)
                fmt_qr.setCellPadding(0)
                fmt_qr.setLeftMargin(0)
                fmt_qr.setRightMargin(0)
                fmt_qr.setTopMargin(0)
                fmt_qr.setBottomMargin(0)
                table.setFormat(fmt_qr)



        if (
            len(tables) != 3
            or tables[0].columns() != 3
            or tables[1].columns() != 3
            or tables[2].columns() != 7
        ):
            QMessageBox.warning(
                self,
                "Structure du document",
                "Les tableaux du bulletin n'ont pas la structure attendue.\n"
                "La correction de largeur n'a pas pu être appliquée.",
            )
            return False



        table_entete, table_identite, table_notes = tables

        # Masquer le cadrillage des tableaux d'en-tête
        # (Union des Comores / logo / arabe) et d'identité.
        for table_sans_cadrillage in (
            table_entete,
            table_identite,
        ):
            fmt_sans = table_sans_cadrillage.format()
            fmt_sans.setBorder(0)
            table_sans_cadrillage.setFormat(fmt_sans)



        configurations = [
            (table_entete, [41, 18, 41]),
            (table_identite, [34, 29, 37]),
            (table_notes, [2, 15, 10, 10, 10, 12, 41]),
        ]



        for table, widths in configurations:
            fmt = table.format()
            fmt.setWidth(
                QTextLength(
                    QTextLength.Type.PercentageLength,
                    100,
                )
            )
            fmt.setColumnWidthConstraints([
                QTextLength(
                    QTextLength.Type.PercentageLength,
                    width,
                )
                for width in widths
            ])
            fmt.setAlignment(Qt.AlignmentFlag.AlignLeft)
            fmt.setLeftMargin(0)
            fmt.setRightMargin(0)
            fmt.setTopMargin(0)
            fmt.setBottomMargin(0)
            fmt.setCellSpacing(0)
            fmt.setCellPadding(5)
            table.setFormat(fmt)



        cell = table_identite.cellAt(0, 1)
        cursor = cell.firstCursorPosition()
        cursor.setPosition(
            cell.lastCursorPosition().position(),
            QTextCursor.MoveMode.KeepAnchor,
        )
        block_format = cursor.blockFormat()
        block_format.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        cursor.mergeBlockFormat(block_format)



        notes_format = table_notes.format()
        notes_format.setBorderCollapse(True)
        notes_format.setBorder(96.0 / 72.0)
        table_notes.setFormat(notes_format)



        from PySide6.QtGui import QTextCharFormat



        titre_cursor = document.find("BULLETIN DE NOTES")



        if not titre_cursor.isNull():
            titre_format = QTextCharFormat()
            titre_format.setFontPointSize(18.0)
            titre_format.setFontWeight(QFont.Weight.Bold)
            titre_cursor.mergeCharFormat(titre_format)



            titre_bloc = titre_cursor.blockFormat()
            titre_bloc.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            titre_cursor.mergeBlockFormat(titre_bloc)



        self.apercu_label.viewport().update()
        return True



    def _construire_html_maternelle(
        self,
        h,
        eleve_nom,
        classe,
        annee,
        bimestre,
        cipr,
        etablissement,
        nis,
        code,
        matricule,
        effectif,
        rang_html,
        absences,
        presence_possible,
        date_naissance,
        lieu_naissance,
        sexe,
        emblem_html,
        chef,
    ):
        """Construit le bulletin HTML spécifique aux classes maternelles."""



        lignes_matieres = []


        descriptions_list = [
            " ".join(
                self.matieres_descriptions.get(
                    self._table_text(r, 0).strip(), ""
                ).split()
            )
            for r in range(self.table_notes.rowCount())
        ]


        row_spans = []
        i = 0
        n = len(descriptions_list)
        while i < n:
            j = i
            while (
                j + 1 < n
                and descriptions_list[j + 1] == descriptions_list[i]
            ):
                j += 1
            for k in range(i, j + 1):
                row_spans.append(
                    (j - i + 1) if k == i else 0
                )
            i = j + 1



        for row in range(self.table_notes.rowCount()):
            matiere = self._table_text(row, 0)
            enseignant = self._table_text(row, 1)



            combo = self.table_notes.cellWidget(row, 2)
            niveau = combo.currentText() if combo else ""



            nom_seul = (
                enseignant.split(" ")[0]
                if enseignant
                else ""
            )
            enseignant_html = (
                "<br/><i style='font-size:5pt;'>"
                f"{h(enseignant)}</i>"
                if enseignant
                else ""
            )



            appreciation = self._get_appreciation_for_niveau(
                niveau
            )


            span = (
                row_spans[row]
                if row < len(row_spans)
                else 0
            )


            description = self.matieres_descriptions.get(
                str(matiere).strip(), ""
            )


            cellule_description = (
                f'<td rowspan="{span}" align="right" '
                f'valign="middle" '
                f'style="background-color:#4B5563;">'
                f'{self._texte_vertical(description, couleur="#ffffff", fond=None)}</td>'
                if span > 0
                else ""
            )



            lignes_matieres.append(
                "<tr>"
                f"{cellule_description}"
                f'<td align="left" valign="middle"><b>{h(matiere)}</b>'
                f"{enseignant_html}</td>"
                f'<td align="center" valign="middle"><b>{h(niveau)}</b></td>'
                f'<td align="center" valign="middle">{h(appreciation)}</td>'
                "</tr>"
            )



        if not lignes_matieres:
            lignes_matieres.append(
                '<tr><td colspan="4" align="center">'
                "Aucune matière chargée.<br/>"
                "Utilisez « Recharger les matières » "
                "dans l’onglet Édition des notes."
                "</td></tr>"
            )



        bilan_lignes = []



        if hasattr(self, "table_bilan"):
            for row in range(self.table_bilan.rowCount()):
                libelle_item = self.table_bilan.item(row, 0)
                libelle = (
                    libelle_item.text()
                    if libelle_item
                    else ""
                )



                combo = self.table_bilan.cellWidget(row, 1)
                mention = combo.currentText() if combo else ""




                # Les mentions d'observations ne sont affichées
                # que pour le Bimestre 5.
                if bimestre != "Bimestre 5":
                    mention = ""
                cellule_chef = ""
                if row == 0:
                    cellule_chef = (
                        f'<td rowspan="{self.table_bilan.rowCount()}" '
                        'valign="middle" align="center">'
                        f'<b>{h(chef)}</b>'
                        '</td>'
                    )
                bilan_lignes.append(
                    "<tr>"
                    f'<td align="left"><b>{h(libelle)}</b></td>'
                    f'<td align="center"><b>{h(mention)}</b></td>'
                    + cellule_chef +
                    "</tr>"
                )



        appreciation_direction = ""



        if hasattr(self, "table_bilan"):
            # La colonne fusionnée commence à la ligne 2
            # (index 1) depuis la suppression de la ligne
            # « BILAN DE FIN D'ANNEE ».
            item = self.table_bilan.item(1, 2)
            appreciation_direction = (
                item.text() if item else ""
            )



        html = f"""
<html>
<head>
<meta charset="utf-8"/>
<style>
    body {{
        font-family: Arial, sans-serif;
        font-size: 9pt;
        color: #173c6d;
    }}
    p {{
        margin-top: 0;
        margin-bottom: 1px;
    }}
    td {{
        vertical-align: top;
    }}
    .bulletin-maternelle th {{
        background-color: #e8f1fb;
        font-size: 8.5pt;
    }}
    .bulletin-maternelle td {{
        font-size: 8.5pt;
    }}
</style>
</head>
<body>



<table cellspacing="0" cellpadding="4" border="0">
<tr>
    <td align="center">
        <p style="font-size:14pt;">
            <b>UNION DES COMORES</b>
        </p>
        <p><i>Unité - Solidarité - Développement</i></p>
        <p style="font-size:8pt;">
            <b>
                Ministère de l’Éducation Nationale,
                de l’Enseignement, de la Recherche Scientifique,
                de la Formation et de l’Insertion Professionnelle
            </b>
        </p>
    </td>
    <td align="center">{emblem_html}</td>
    <td align="center" dir="rtl">
        <p style="font-size:14pt;">
            <b>جمهورية القمر المتحدة</b>
        </p>
        <p>وحدة - تضامن - تنمية</p>
        <p style="font-size:8pt;">
            <b>
                وزارة التربية الوطنية والتعليم والبحث العلمي
                والتكوين والإدماج المهني
            </b>
        </p>
    </td>
</tr>
</table>



<p align="center" style="font-size:16pt; margin-top:2px;">
    <b>BULLETIN DE NOTES</b>
</p>



<table cellspacing="0" cellpadding="5" border="0">
<tr>
    <td align="left">
        <p><b>Nom &amp; prénom :</b> <i>{h(eleve_nom)}</i></p>
        <p><b>NIS :</b> <i>{h(nis)}</i></p>
        <p><b>Date de naissance :</b> <i>{h(date_naissance)}</i></p>
        <p><b>Lieu de naissance :</b> <i>{h(lieu_naissance)}</i></p>
        <p><b>Sexe :</b> <i>{h(sexe)}</i></p>
    </td>



    <td align="left">
        <p><b>CIPR :</b> <i>{h(cipr)}</i></p>
        <p><b>Établissement :</b> <i>{h(etablissement)}</i></p>
        <p><b>Matricule :</b> <i>{h(matricule)}</i></p>
        <p><b>Rang :</b> <i>{rang_html}</i></p>
        <p><b>Présence possible :</b> <i>{h(presence_possible)}</i></p>
    </td>



    <td align="left">
        <p><b>Année scolaire :</b> <i>{h(annee)}</i></p>
        <p><b>Bimestre :</b> <i>{h(bimestre)}</i></p>
        <p><b>Absences :</b> <i>{h(absences)}</i></p>
        <p><b>Classe :</b> <i>{h(classe)}</i></p>
        <p><b>Effectif :</b> <i>{h(effectif)}</i></p>
    </td>
</tr>
</table>



<p style="margin-bottom:3px;"></p>



<table class="bulletin-maternelle" cellspacing="0" cellpadding="2" border="1">
<tr>
    <th width="6%" style="background-color:#4B5563;"></th>
    <th width="40%" style="font-size:11pt;">Compétences observables</th>
    <th width="24%" style="font-size:11pt;">Niveau développement</th>
    <th width="30%" style="font-size:9pt;">APPRECIATIONS ET SIGNATURES DES ENSEIGNANTS</th>
</tr>



{''.join(lignes_matieres)}



</table>



<table class="bulletin-maternelle" cellspacing="0" cellpadding="2" border="1">
<tr>
    <th width="46%">BILAN DE FIN D'ANNEE</th>
    <th width="24%">MENTIONS D'OBSERVATIONS</th>
    <th width="30%">Cachet et Signature du chef de l’établissement</th>
</tr>



{''.join(bilan_lignes)}



<tr>
    <td colspan="3">
        <b>APPRECIATION GENERALE DE LA DIRECTION :
        <span style="font-size:14pt; color:green;">
        {h(appreciation_direction.upper())}
        </span></b>
    </td>
</tr>



</table>



<!-- Bloc "Cachet et Signature du chef de l'Etablissement" temporairement masqué -->



</body>
</html>
"""



        return html



    # ========================================================
    # IMPRESSION ET PDF
    # ========================================================
    def _dessiner_bulletin_une_page(self, device):
        """Dessine le bulletin sur une seule page du périphérique."""
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QPainter, QTextTable



        document = self.apercu_label.document().clone(self)



        try:
            document.setDocumentMargin(0)



            painter = QPainter()



            if not painter.begin(device):
                raise RuntimeError(
                    "Impossible de démarrer le rendu du bulletin."
                )



            try:
                dpi = float(device.logicalDpiX())



                usable = device.pageLayout().paintRectPixels(
                    int(round(dpi))
                )



                page_width = float(usable.width())
                page_height = float(usable.height())



                document_width = page_width * 96.0 / dpi
                document.setTextWidth(document_width)



                def apply_borders(frame):
                    for child in frame.childFrames():
                        if isinstance(child, QTextTable):
                            if child.columns() == 7:
                                fmt = child.format()
                                fmt.setBorderCollapse(True)
                                fmt.setBorder(96.0 / 72.0)
                                child.setFormat(fmt)



                        apply_borders(child)



                if not self._est_classe_maternelle():
                    apply_borders(document.rootFrame())



                size = document.documentLayout().documentSize()



                if size.width() <= 0 or size.height() <= 0:
                    raise RuntimeError("Le bulletin est vide.")



                scale = min(
                    page_width / size.width(),
                    page_height / size.height(),
                )




                offset_x = (
                    page_width - size.width() * scale
                ) / 2.0



                painter.translate(offset_x, 0)
                painter.scale(scale, scale)



                document.drawContents(
                    painter,
                    QRectF(
                        0,
                        0,
                        size.width(),
                        size.height(),
                    ),
                )



            finally:
                painter.end()



        finally:
            document.deleteLater()



    def imprimer_bulletin(self):
        """Imprime le bulletin sur une seule page A4 portrait."""
        if not self.generer_apercu():
            return



        printer = QPrinter(QPrinter.HighResolution)
        printer.setPageSize(QPageSize(QPageSize.A4))
        printer.setPageOrientation(QPageLayout.Portrait)
        printer.setPageMargins(
            QMarginsF(10, 10, 10, 10),
            QPageLayout.Millimeter,
        )



        dialog = QPrintDialog(printer, self)



        if dialog.exec() != QDialog.Accepted:
            return



        printer.setPageSize(QPageSize(QPageSize.A4))
        printer.setPageOrientation(QPageLayout.Portrait)
        printer.setPageMargins(
            QMarginsF(10, 10, 10, 10),
            QPageLayout.Millimeter,
        )



        try:
            self._dessiner_bulletin_une_page(printer)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur d'impression",
                str(error),
            )
            return



        self.bulletin_printed.emit()



    def exporter_pdf(self):
        """Exporte le bulletin sur une seule page A4 portrait."""
        if not self.generer_apercu():
            return



        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Exporter le bulletin en PDF",
            "bulletin_eleve.pdf",
            "Fichiers PDF (*.pdf)",
        )



        if not file_path:
            return



        if not file_path.lower().endswith(".pdf"):
            file_path += ".pdf"



        try:
            writer = QPdfWriter(file_path)
            writer.setResolution(300)
            writer.setPageSize(QPageSize(QPageSize.A4))
            writer.setPageOrientation(QPageLayout.Portrait)
            writer.setPageMargins(
                QMarginsF(10, 10, 10, 10),
                QPageLayout.Millimeter,
            )



            try:
                self._dessiner_bulletin_une_page(writer)
            finally:
                del writer



            pdf_path = Path(file_path)



            if (
                not pdf_path.exists()
                or pdf_path.stat().st_size == 0
            ):
                raise RuntimeError(
                    "Le PDF n'a pas été créé correctement."
                )



        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur d'export",
                str(error),
            )
            return



        QMessageBox.information(
            self,
            "Export PDF",
            f"Bulletin exporté sur une page :\n{file_path}",
        )



    # ========================================================
    def exporter_pdf_vers(self, file_path):
        """Exporte le bulletin vers le chemin donné (sans boîte de dialogue).
        Retourne le chemin du PDF créé, ou None en cas d'échec."""
        if not self.generer_apercu():
            return None

        file_path = str(file_path)
        if not file_path.lower().endswith(".pdf"):
            file_path += ".pdf"

        try:
            writer = QPdfWriter(file_path)
            writer.setResolution(300)
            writer.setPageSize(QPageSize(QPageSize.A4))
            writer.setPageOrientation(QPageLayout.Portrait)
            writer.setPageMargins(
                QMarginsF(10, 10, 10, 10),
                QPageLayout.Millimeter,
            )
            try:
                self._dessiner_bulletin_une_page(writer)
            finally:
                del writer

            pdf_path = Path(file_path)
            if (
                not pdf_path.exists()
                or pdf_path.stat().st_size == 0
            ):
                raise RuntimeError(
                    "Le PDF n'a pas été créé correctement."
                )
            return str(pdf_path)
        except Exception:
            return None

    # OUTILS
    # ========================================================



    def _table_text(self, row, column):
        item = self.table_notes.item(row, column)
        return item.text().strip() if item else ""



    _PHRASES_CONSEIL = {
        "felicitations": [
            "Excellent bimestre. L'élève fait preuve de curiosité, de rigueur et d'une grande autonomie dans son travail.",
            "Très bons résultats dans l'ensemble. Félicitations pour ce sérieux et cette participation active en classe.",
            "Un bimestre remarquable. L'élève assimile les notions avec aisance et aide volontiers ses camarades.",
        ],
        "encouragements": [
            "Bon bimestre. Le travail est régulier et l'attitude en classe est très positive. Continue ainsi.",
            "Ensemble satisfaisant. L'élève est attentif et appliqué, ce qui lui permet de progresser régulièrement.",
            "Des résultats encourageants. Poursuis tes efforts de concentration pour gagner encore en précision.",
            "Bimestre en progrès. Les efforts fournis commencent à porter leurs fruits, il faut continuer sur cette lancée.",
            "Des résultats encore un peu justes, mais une réelle bonne volonté. Prends confiance en toi et n'hésite pas à poser des questions.",
            "L'élève est volontaire mais rencontre encore quelques difficultés de lecture et de compréhension. Il faut poursuivre le travail régulier à la maison.",
        ],
        "avertissements": [
            "Des capacités certaines, mais les résultats sont freinés par un manque d'attention et de nombreux bavardages.",
            "Bimestre fragile. L'élève doit apprendre à canaliser son énergie et à mieux écouter les consignes pour progresser.",
            "Le travail manque de régularité et de soin. Une attitude plus sérieuse en classe est attendue au prochain bimestre.",
            "Bimestre difficile. L'élève peine à suivre le rythme de la classe et a besoin d'un accompagnement renforcé pour consolider les bases.",
            "Des acquis encore trop fragiles malgré une bonne attitude. Un soutien ciblé sera mis en place pour l'aider à surmonter ses blocages.",
        ],
    }

    def _infos_bulletin_serveur(self):
        """Absences, présences, observation et cases saisies sur le mobile."""
        import urllib.parse
        if not getattr(self, "eleve_id", None):
            return {}
        bim = self.combo_bimestre.currentText().strip()
        rep = self.api_client.request(
            "GET",
            f"/api/bulletin-infos/{self.eleve_id}"
            f"?bimestre={urllib.parse.quote(bim)}",
            authenticated=True,
        )
        if hasattr(rep, "json"):
            rep = rep.json()
        return rep if isinstance(rep, dict) else {}

    def _maj_observations_conseil(self):
        """Filtre la liste des observations selon les cases cochées."""
        combo = self.input_observations_conseil
        choisie = combo.currentText().strip()

        phrases = []
        if self.checkbox_felicitations.isChecked():
            phrases += self._PHRASES_CONSEIL["felicitations"]
        if self.checkbox_encouragement.isChecked():
            phrases += self._PHRASES_CONSEIL["encouragements"]
        if self.checkbox_avertissement.isChecked():
            phrases += self._PHRASES_CONSEIL["avertissements"]

        combo.blockSignals(True)
        combo.clear()
        combo.addItem("")
        for i, phrase in enumerate(phrases, start=1):
            combo.addItem(phrase)
            combo.setItemData(i, phrase, Qt.ToolTipRole)
        idx = combo.findText(choisie) if choisie in phrases else 0
        combo.setCurrentIndex(max(idx, 0))
        combo.blockSignals(False)
        combo.setToolTip(combo.currentText())

    def _appliquer_mentions_auto(self):
        """Bimestre 5 : mention = niveau le plus frequent du groupe
        sur les bimestres 1 a 5."""
        if self.combo_bimestre.currentText().strip() != "Bimestre 5":
            return
        if not self.eleve_id or not hasattr(self, "table_bilan"):
            return

        import unicodedata
        from collections import Counter

        def norme(texte):
            texte = unicodedata.normalize(
                "NFD", str(texte or "").strip().upper()
            )
            texte = "".join(
                c for c in texte if unicodedata.category(c) != "Mn"
            )
            return " ".join(texte.split())

        groupes = {}
        for row in range(self.table_bilan.rowCount()):
            item = self.table_bilan.item(row, 0)
            if item:
                groupes[norme(item.text())] = row

        descriptions = getattr(self, "matieres_descriptions", {}) or {}

        def groupe_de(matiere):
            desc = norme(descriptions.get(str(matiere).strip(), ""))
            if not desc:
                return None
            if desc in groupes:
                return desc
            for cle in groupes:
                if desc in cle or cle in desc:
                    return cle
            return None

        compteurs = {cle: Counter() for cle in groupes}
        non_classees = set()

        for n in range(1, 6):
            try:
                rep = self.api_client.request(
                    "GET",
                    f"/api/students/{self.eleve_id}/notes"
                    f"?bimestre=Bimestre {n}",
                    authenticated=True,
                )
            except Exception:
                continue
            liste = rep if isinstance(rep, list) else rep.get("items", [])
            for note in liste:
                niveau = str(
                    note.get("niveau_developpement") or ""
                ).strip().upper()
                if niveau not in self.NIVEAUX_DEVELOPPEMENT:
                    continue
                cle = groupe_de(note.get("matiere", ""))
                if cle is None:
                    non_classees.add(str(note.get("matiere", "")))
                    continue
                compteurs[cle][niveau] += 1

        for row in groupes.values():
            combo = self.table_bilan.cellWidget(row, 1)
            if combo:
                combo.setCurrentIndex(0)

        for cle, row in groupes.items():
            compteur = compteurs[cle]
            if not compteur:
                continue
            maxi = max(compteur.values())
            for niveau in self.NIVEAUX_DEVELOPPEMENT:
                if compteur.get(niveau, 0) == maxi:
                    combo = self.table_bilan.cellWidget(row, 1)
                    if combo:
                        idx = combo.findText(niveau)
                        if idx >= 0:
                            combo.setCurrentIndex(idx)
                    break

        if non_classees:
            print("[BILAN] matieres sans groupe reconnu :",
                  sorted(non_classees))

    def _to_float(self, value):
        import math



        try:
            number = float(str(value).replace(",", ".").strip())
            return number if math.isfinite(number) else None
        except (TypeError, ValueError):
            return None



    def _format_number(self, value):
        if value is None:
            return ""
        return f"{value:.2f}".rstrip("0").rstrip(".")



    def _format_rang_eleve(self, rang, effectif):
        """Formate le rang : 1er/35, 2e/35, 21e/35."""
        rang_txt = str(rang or "").strip()
        effectif_txt = str(effectif or "").strip()



        if not rang_txt:
            return ""



        try:
            rang_nombre = int(float(rang_txt.replace(",", ".")))
        except (TypeError, ValueError):
            return (
                f"{rang_txt}/{effectif_txt}"
                if effectif_txt
                else rang_txt
            )



        if rang_nombre == 1:
            suffixe = "<sup>er</sup>"
        else:
            suffixe = "<sup>e</sup>"

        marqueur = (
            "-EX"
            if getattr(
                self, "_rang_ex_aequo", False
            )
            else ""
        )

        if effectif_txt:
            return (
                f"{rang_nombre}{suffixe}"
                f"{marqueur}/{effectif_txt}"
            )

        return f"{rang_nombre}{suffixe}{marqueur}"



    def _appreciation_generale(self, moyenne):
        if moyenne is None:
            return ""
        if moyenne < 10:
            return "Insuffisant"
        if moyenne < 12:
            return "Passable"
        if moyenne < 14:
            return "Assez bien"
        if moyenne < 16:
            return "Bien"
        return "Très bien"



