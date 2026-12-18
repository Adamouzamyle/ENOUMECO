# -*- coding: utf-8 -*-
from __future__ import annotations

import traceback
import time

import os
import sys
from pathlib import Path
from typing import Any, Dict, Optional

from PySide6.QtCore import QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QMessageBox, QStackedWidget, QFileDialog,
)

from services.api_client import APIClient

from views.login_view import LoginView
from PySide6.QtWidgets import QTabWidget



# ==============================================================
# RESSOURCES
# ==============================================================

def resource_path(relative_path: str) -> str:
    """Retourne le chemin absolu d'une ressource (Python ou PyInstaller)."""
    if hasattr(sys, "_MEIPASS"):
        base_path = Path(sys._MEIPASS)
    else:
        base_path = Path(__file__).resolve().parent
    return str(base_path / relative_path)


# ==============================================================
# THREAD UTILISATEUR
# ==============================================================

class UserThread(QThread):
    finished = Signal(object)
    error = Signal(str)

    def __init__(self, api_client: APIClient, parent=None):
        super().__init__(parent)
        self.api_client = api_client

    def run(self):
        try:
            user_info = self.api_client.get_current_user()
            try:
                infos = self.api_client.request(
                    "GET",
                    "/api/auth/fonction?matricule="
                    + str(user_info.get("username", "")),
                    authenticated=False,
                )
                user_info["fonction"] = str(
                    infos.get("fonction") or ""
                )
                user_info["type_utilisateur"] = str(
                    infos.get("type") or ""
                )
                user_info["classes_enseignant"] = list(
                    infos.get("classes") or []
                )
            except Exception:
                user_info["fonction"] = ""
                user_info["type_utilisateur"] = ""
                user_info["classes_enseignant"] = []
            self.finished.emit(user_info)
        except Exception as error:
            self.error.emit(str(error))


# ==============================================================
# FENÊTRE PRINCIPALE
# ==============================================================

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.api_client = APIClient()
        self.user_info: Dict[str, Any] = {}

        self.login_view: Optional[LoginView] = None
        self.dashboard: Optional[DashboardView] = None
        self.student_list: Optional[StudentListView] = None
        self.student_form: Optional[StudentFormView] = None
        self.payment_form: Optional[PaymentFormView] = None
        self.settings_view: Optional[SettingsView] = None
        self.evaluation_view: Optional[EvaluationView] = None
        self.bulletin_view: Optional[BulletinView] = None
        self.user_thread: Optional[UserThread] = None
        self.stack: Optional[QStackedWidget] = None

        self.init_ui()

    # ==========================================================
    # INTERFACE
    # ==========================================================

    def init_ui(self):
        self.setWindowTitle("ENOUMECO - Gestion d'établissement scolaire")
        self.setMinimumSize(1200, 750)

        icon_path = resource_path(os.path.join("assets", "icons", "Icone Enoumeco.ico"))
        if os.path.isfile(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self.stack = QStackedWidget()
        self.setCentralWidget(self.stack)

        logo_path = resource_path(os.path.join("assets", "images", "logo Enoumeco.png"))

        self.login_view = LoginView(self.api_client, logo_path=logo_path, icon_path=icon_path)
        self.login_view.login_success.connect(self.on_login_success)

        self.stack.addWidget(self.login_view)
        self.stack.setCurrentWidget(self.login_view)

    # ==========================================================
    # UTILITAIRES THREAD
    # ==========================================================

    @staticmethod
    def is_thread_running(thread: Optional[QThread]) -> bool:
        if thread is None:
            return False
        try:
            return thread.isRunning()
        except RuntimeError:
            return False

    # ==========================================================
    # CONNEXION
    # ==========================================================

    def on_login_success(self, login_data: Dict[str, Any]):
        if self.is_thread_running(self.user_thread):
            return

        self.user_thread = UserThread(self.api_client, self)
        self.user_thread.finished.connect(self.on_user_loaded)
        self.user_thread.error.connect(self.on_user_error)
        self.user_thread.finished.connect(self.user_thread.deleteLater)
        self.user_thread.error.connect(self.user_thread.deleteLater)
        self.user_thread.start()

    def on_user_loaded(self, user_info: Any):
        try:
            if isinstance(user_info, dict):
                self.user_info = user_info
            else:
                self.user_info = {}

            # DEBUG USER INFO (temporaire)
            pass
            pass
            pass

            # UTILISATEUR PROPRIETE
            QApplication.instance().setProperty(
                "utilisateur_connecte",
                self.user_info.get("username", ""),
            )

            if self.dashboard is not None:
                self.stack.removeWidget(self.dashboard)
                self.dashboard.deleteLater()
                self.dashboard = None
            self.create_dashboard()

            self.stack.setCurrentWidget(self.dashboard)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur d'affichage",
                "La connexion au serveur a réussi, mais le tableau de bord n'a pas pu être chargé.\n\n" + str(error),
            )

    def on_user_error(self, error_message: str):
        QMessageBox.critical(
            self,
            "Erreur",
            "Impossible de récupérer les informations de l'utilisateur.\n\n" + error_message,
        )

    # ==========================================================
    # DASHBOARD
    # ==========================================================


    @staticmethod
    def _norm_onglet(texte) -> str:
        """Libelle sans emoji, accents, casse ni ponctuation."""
        import unicodedata
        base = unicodedata.normalize("NFKD", str(texte or ""))
        base = "".join(c for c in base if not unicodedata.combining(c))
        base = "".join(c if (c.isalnum() or c.isspace()) else " " if c in "-_/" else "" for c in base)
        return " ".join(base.lower().split())

    def _appliquer_permissions_module(self, module: str, vue) -> None:
        """Masque les onglets et boutons non autorises dans un module."""
        permissions = getattr(self, "permissions_courantes", {}) or {}
        if permissions.get("acces_complet"):
            return
        onglets_autorises = (permissions.get("onglets") or {}).get(module)
        if not onglets_autorises:
            return
        autorises_norm = {self._norm_onglet(o) for o in onglets_autorises}
        for onglet_widget in vue.findChildren(QTabWidget):
            for i in range(onglet_widget.count()):
                onglet_widget.setTabVisible(
                    i,
                    self._norm_onglet(onglet_widget.tabText(i)) in autorises_norm,
                )
        if module == "Scolarité":
            correspondance = {
                "btn_add": "Ajouter un nouvel élève",
                "btn_edit": "Modifier l'élève",
                "btn_delete": "Supprimer",
                "btn_bulletin": "Bulletin",
                "btn_bulletins_multiples": "Bulletins multiples",
                "btn_paiement": "Paiement",
                "btn_tresorerie": "Trésorerie",
                "btn_convocation": "Convocation",
                "btn_creer_cs": "Créer Un CS",
                "btn_creer_cr": "Créer Un CR",
            }
            for nom_bouton, onglet in correspondance.items():
                bouton = getattr(vue, nom_bouton, None)
                if bouton is not None:
                    bouton.setVisible(onglet in onglets_autorises)

    def _ouvrir_avec_chargement(self, action, nom):
        from PySide6.QtCore import QTimer, Qt
        from PySide6.QtWidgets import QLabel

        if not hasattr(self, "_page_chargement"):
            self._page_chargement = QLabel()
            self._page_chargement.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self._page_chargement.setStyleSheet(
                "font-size:18px; font-weight:bold; color:#0B4EA2;"
                "background:#F4F7FB;"
            )
            self.stack.addWidget(self._page_chargement)

        self._page_chargement.setText(
            f"Chargement du module {nom}..."
        )
        self.stack.setCurrentWidget(self._page_chargement)
        QTimer.singleShot(30, action)

    def create_dashboard(self):
        self.payroll_view = None
        self.avancement_view = None
        self.evaluation_ponctualites_view = None
        self.recouvrement_view = None
        permissions = {}
        try:
            permissions = self.api_client.request(
                "GET",
                "/api/users/me/permissions",
                authenticated=True,
            )
        except Exception:
            permissions = {"acces_complet": True}
        self.permissions_courantes = permissions
        from views.dashboard_view import DashboardView
        self.dashboard = DashboardView(
            self.user_info,
            permissions=permissions,
        )

        self.dashboard.scolarite_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_scolarite, "Scolarite"))
        self.dashboard.caisse_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_caisse, "Boutique"))
        self.dashboard.comptabilite_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_comptabilite, "Comptabilite"))
        self.dashboard.personnel_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_personnel, "Transport"))
        self.dashboard.paie_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_paie, "Paie"))
        self.dashboard.administration_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_parametrage, "Administration"))
        self.dashboard.logout_clicked.connect(self.logout)
        self.dashboard.maintenance_clicked.connect(
            self.ouvrir_maintenance
        )
        self.dashboard.avancement_ecolage_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_avancement_ecolage, "Avancement ecolage"))
        self.dashboard.evaluation_ponctualites_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_evaluation_ponctualites, "Evaluation ponctualites"))
        self.dashboard.recouvrement_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_recouvrement, "Recouvrement"))
        self.dashboard.devoirs_scolaires_clicked.connect(lambda: self._ouvrir_avec_chargement(self.go_to_devoirs_scolaires, "Devoirs scolaires"))

        self.stack.addWidget(self.dashboard)

    # ==========================================================
    # SCOLARIT
    # ==========================================================

    def go_to_scolarite(self):
        try:
            if self.student_list is None:
                classes_enseignant = (
                    self.user_info.get("classes_enseignant") or None
                ) if self.user_info.get(
                    "type_utilisateur"
                ) == "enseignant" else None
                from views.student_list_view import StudentListView
                self.student_list = StudentListView(
                    self.api_client,
                    self,
                    classes_autorisees=classes_enseignant,
                )

                self.student_list.back_requested.connect(self.go_to_dashboard)
                self.student_list.add_student_requested.connect(self.go_to_student_form)
                self.student_list.edit_student_requested.connect(self.go_to_student_edit)
                self.student_list.evaluations_requested.connect(self.go_to_evaluations)

                # Connexion du signal bulletin
                self.student_list.open_bulletin_module.connect(
                    self.ouvrir_bulletin_pour_eleve
                )

                # Connexion du signal notes par bimestre
                self.student_list.open_notes_bimestre_module.connect(
                    self.ouvrir_notes_par_bimestre_pour_eleve
                )

                # Import/Export
                self.student_list.import_students_requested.connect(self.import_students_from_excel)
                self.student_list.import_photos_requested.connect(self.import_students_photos)
                self.student_list.export_excel_requested.connect(self.export_students_to_excel)
                self.student_list.export_pdf_requested.connect(self.export_students_to_pdf)

                self.stack.addWidget(self.student_list)
                self._appliquer_permissions_module('Scolarité', self.student_list)

            self.stack.setCurrentWidget(self.student_list)
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, self.student_list.load_students)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur - Scolarité",
                "Impossible d'ouvrir le module Scolarité.\n\n" + str(error),
            )

    # ==========================================================
    # FORMULAIRE LVE
    # ==========================================================

    def remove_student_form(self):
        if self.student_form is None:
            return
        self.stack.removeWidget(self.student_form)
        self.student_form.deleteLater()
        self.student_form = None

    def go_to_student_form(self):
        try:
            self.remove_student_form()
            from views.student_form_view import StudentFormView
            self.student_form = StudentFormView(self.api_client, parent=self)
            self.student_form.back_requested.connect(self.go_to_student_list)
            self.student_form.student_created.connect(self.on_student_created)

            self.stack.addWidget(self.student_form)
            self.stack.setCurrentWidget(self.student_form)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur",
                "Impossible d'ouvrir le formulaire d'inscription.\n\n" + str(error),
            )

    def go_to_student_edit(self, student: Dict[str, Any]):
        try:
            if not student:
                QMessageBox.warning(self, "Modification", "Aucun élève n'a été sélectionné.")
                return

            self.remove_student_form()
            from views.student_form_view import StudentFormView
            self.student_form = StudentFormView(self.api_client, student=student, parent=self)
            self.student_form.back_requested.connect(self.go_to_student_list)
            self.student_form.student_updated.connect(self.on_student_updated)

            self.stack.addWidget(self.student_form)
            self.stack.setCurrentWidget(self.student_form)

        except Exception as error:
            # DEBUG OUVERTURE FORMULAIRE
            traceback.print_exc()

            QMessageBox.critical(
                self,
                "Erreur - Modification",
                "Impossible d'ouvrir le formulaire de modification.\n\n" + str(error),
            )

    def go_to_student_list(self):
        if self.student_list is None:
            self.go_to_scolarite()
            return

        self.stack.setCurrentWidget(self.student_list)
        from PySide6.QtCore import QTimer
        QTimer.singleShot(0, self.student_list.load_students)

    def on_student_created(self):
        self.go_to_student_list()

    def on_student_updated(self):
        self.go_to_student_list()

    # ==========================================================
    # ÉVALUATIONS
    # ==========================================================

    def go_to_evaluations(self, student: Dict[str, Any]):
        try:
            if self.evaluation_view is None:
                from views.evaluation_view import EvaluationView
                self.evaluation_view = EvaluationView(self.api_client, parent=self)
                self.evaluation_view.back_clicked.connect(self.go_to_student_list)
                self.evaluation_view.evaluation_saved.connect(self.go_to_student_list)
                self.stack.addWidget(self.evaluation_view)

            self.stack.setCurrentWidget(self.evaluation_view)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur - Évaluations",
                "Impossible d'ouvrir le module Évaluations.\n\n" + str(error),
            )

    # ==========================================================
    # CAISSE
    # ==========================================================

    def go_to_caisse(self):
        try:
            if not hasattr(self, "bibliotheque") or self.bibliotheque is None:
                from views.bibliotheque_view import BibliothequeView
                self.bibliotheque = BibliothequeView(
                    self.api_client, self.user_info
                )
                self.bibliotheque.back_requested.connect(
                    self.go_to_dashboard
                )
                self.stack.addWidget(self.bibliotheque)
                self._appliquer_permissions_module('Boutique Scolaire', self.bibliotheque)
            self.stack.setCurrentWidget(self.bibliotheque)
        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur - Bibliotheque",
                "Impossible d'ouvrir le module Bibliotheque.\n\n"
                + str(error),
            )
            self.go_to_dashboard()


    def on_payment_created(self):
        self.go_to_dashboard()

    # ==========================================================
    # PARAMÉTRAGE
    # ==========================================================

    def go_to_parametrage(self):
        try:
            if self.settings_view is None:
                from views.settings_view import SettingsView
                self.settings_view = SettingsView(self.api_client, self)
                self.settings_view.back_clicked.connect(self.go_to_dashboard)
                self.stack.addWidget(self.settings_view)
                self._appliquer_permissions_module('Administration', self.settings_view)

            self.stack.setCurrentWidget(self.settings_view)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur - Paramétrage",
                "Impossible d'ouvrir le module Paramétrage.\n\n" + str(error),
            )

    # ==========================================================
    # MODULES  VENIR
    # ==========================================================

    def go_to_comptabilite(self):
        try:
            from views.comptabilite_view import ComptabiliteView

            if not hasattr(self, "comptabilite_view") or self.comptabilite_view is None:
                self.comptabilite_view = ComptabiliteView(self.api_client)
                self.comptabilite_view.back_requested.connect(
                    lambda: self.stack.setCurrentWidget(self.dashboard)
                )
                self.stack.addWidget(self.comptabilite_view)
                self._appliquer_permissions_module('Comptabilité', self.comptabilite_view)

            self.stack.setCurrentWidget(self.comptabilite_view)
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, self.comptabilite_view.actualiser)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Comptabilité",
                "Impossible d'ouvrir le module Comptabilité.\n\n" + str(error),
            )

    def go_to_personnel(self):
        try:
            from views.transport_view import TransportView

            if not hasattr(self, "transport_view") or self.transport_view is None:
                self.transport_view = TransportView(self.api_client)
                self.transport_view.back_requested.connect(
                    lambda: self.stack.setCurrentWidget(self.dashboard)
                )
                self.stack.addWidget(self.transport_view)
                self._appliquer_permissions_module('Transport', self.transport_view)

            self.stack.setCurrentWidget(self.transport_view)
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, self.transport_view.load_abonnements)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Transport",
                "Impossible d'ouvrir le module Transport.\n\n" + str(error),
            )

    def go_to_paie(self):
        try:
            if self.payroll_view is None:
                from views.payroll_view import PayrollView
                self.payroll_view = PayrollView(self.api_client, self)
                self.payroll_view.back_requested.connect(self.go_to_dashboard)
                self.stack.addWidget(self.payroll_view)
                self._appliquer_permissions_module('Paie', self.payroll_view)

            self.stack.setCurrentWidget(self.payroll_view)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur - Paie",
                "Impossible d'ouvrir le module Paie.\n\n" + str(error),
            )

    # ==========================================================
    # BULLETINS
    # ==========================================================

    def go_to_bulletins(self):
        """Redirige vers Scolarité (les bulletins sont accessibles depuis Scolarité)."""
        self.go_to_scolarite()

    def ouvrir_bulletin_pour_eleve(self, eleve_id, nom, prenom):
        """Ouvre le module bulletin pour l'élève sélectionné."""
        try:
            # 1. Récupérer les données COMPLÈTES de l'élève depuis le cache
            student_data = {}
            if self.student_list and hasattr(self.student_list, "students"):
                for s in self.student_list.students:
                    if str(s.get("id")) == str(eleve_id):
                        student_data = s
                        break

            # 2. Créer ou réutiliser la vue bulletin
            if self.bulletin_view is None:
                from views.bulletin_view import BulletinView
                self.bulletin_view = BulletinView(
                    self.api_client,
                    eleve_id=eleve_id,
                    eleve_nom=nom,
                    eleve_prenom=prenom,
                )
                self.bulletin_view.back_requested.connect(self.go_to_dashboard)
                self.stack.addWidget(self.bulletin_view)
                self._appliquer_permissions_module('Bulletins', self.bulletin_view)

            # 3. Transmettre les données complètes et recharger
            self.bulletin_view.eleve_id = eleve_id
            self.bulletin_view.eleve_nom = nom
            self.bulletin_view.eleve_prenom = prenom
            self.bulletin_view.student_data = student_data
            self.bulletin_view.load_data()

            # 4. Afficher le bulletin
            self.stack.setCurrentWidget(self.bulletin_view)

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur - Bulletins",
                "Impossible d'ouvrir le bulletin de l'élève.\n\n" + str(error),
            )

    def ouvrir_notes_par_bimestre_pour_eleve(self, eleve_id, nom, prenom):
        """Ouvre le module bulletin sur l'onglet Édition des notes."""
        self.ouvrir_bulletin_pour_eleve(eleve_id, nom, prenom)
        if self.bulletin_view is not None:
            self.bulletin_view.tabs.setCurrentIndex(0)

    # ==========================================================
    # DASHBOARD
    # ==========================================================

    def ouvrir_maintenance(self):
        try:
            from pathlib import Path
            from views.maintenance_view import MaintenanceDialog

            racine = Path(__file__).resolve().parents[1]
            dialogue = MaintenanceDialog(racine, self)
            dialogue.exec()
        except Exception as error:
            QMessageBox.critical(
                self, "Maintenance",
                "Impossible d'ouvrir la maintenance.\n\n"
                + str(error),
            )

    def go_to_dashboard(self):
        if self.dashboard is not None:
            self.stack.setCurrentWidget(self.dashboard)

    def go_to_evaluation_ponctualites(self):
        if self.evaluation_ponctualites_view is None:
            from views.evaluation_ponctualites_view import (
                EvaluationPonctualitesView,
            )

            self.evaluation_ponctualites_view = (
                EvaluationPonctualitesView(
                    self.api_client,
                    self,
                )
            )
            self.evaluation_ponctualites_view.back_requested.connect(
                self.go_to_dashboard
            )
            self.stack.addWidget(
                self.evaluation_ponctualites_view
            )
            self._appliquer_permissions_module(
                'Évaluation des ponctualités',
                self.evaluation_ponctualites_view,
            )
        self.stack.setCurrentWidget(
            self.evaluation_ponctualites_view
        )

    def go_to_recouvrement(self):
        if self.recouvrement_view is None:
            from views.recouvrement_view import RecouvrementView
            self.recouvrement_view = RecouvrementView(
                self.api_client,
                self,
            )
            self.recouvrement_view.back_requested.connect(
                self.go_to_dashboard
            )
            self.stack.addWidget(self.recouvrement_view)
        self.recouvrement_view.charger()
        self.stack.setCurrentWidget(self.recouvrement_view)

    def go_to_devoirs_scolaires(self):
        if getattr(self, "devoirs_view", None) is None:
            from views.devoirs_view import DevoirsScolairesView
            self.devoirs_view = DevoirsScolairesView(self.api_client, self)
            self.devoirs_view.back_requested.connect(self.go_to_dashboard)
            self.stack.addWidget(self.devoirs_view)
        self.stack.setCurrentWidget(self.devoirs_view)

    def go_to_avancement_ecolage(self):
        if self.avancement_view is None:
            from views.avancement_ecolage_view import AvancementEcolageView
            self.avancement_view = AvancementEcolageView(
                self.api_client,
                self,
            )
            self.avancement_view.back_requested.connect(
                self.go_to_dashboard
            )
            self.stack.addWidget(self.avancement_view)
            self._appliquer_permissions_module(
                "Avancement d'Ecolage",
                self.avancement_view,
            )
        self.stack.setCurrentWidget(self.avancement_view)

    # ==========================================================
    # IMPORT / EXPORT
    # ==========================================================

    def import_students_from_excel(self):
        """Importe classes/années depuis un Excel (Matricule, Classe, Année scolaire).
        Crée un 2e code si classe/année différentes ; sinon rapport terminal."""
        import pandas as pd
        import unicodedata
        from PySide6.QtWidgets import QFileDialog, QApplication

        file_path, _ = QFileDialog.getOpenFileName(
            self, "Importer classes/années (Matricule, Classe, Année scolaire)",
            "", "Fichiers Excel (*.xlsx *.xls)"
        )
        if not file_path:
            return

        def _norm(s):
            s = str(s).strip().lower()
            s = unicodedata.normalize("NFKD", s)
            return "".join(c for c in s if not unicodedata.combining(c))

        try:
            df = pd.read_excel(file_path, engine="openpyxl")
        except Exception as e:
            QMessageBox.critical(self, "Erreur de lecture", f"Impossible de lire le fichier :\n{e}")
            return

        # --- Mode mise à jour des dates/lieux de naissance ---
        colonnes_trouvees = {_norm(c): c for c in df.columns}
        col_mat = colonnes_trouvees.get("matricule")
        col_date_n = next(
            (v for k, v in colonnes_trouvees.items()
             if k.startswith("date") and "naiss" in k),
            None,
        )
        col_lieu_n = next(
            (v for k, v in colonnes_trouvees.items()
             if "lieu" in k and "naiss" in k),
            None,
        )
        if col_mat and col_date_n and col_lieu_n and not colonnes_trouvees.get("classe"):
            self._importer_maj_naissances(df, col_mat, col_date_n, col_lieu_n)
            return

        colonnes_trouvees = {_norm(c): c for c in df.columns}
        col_mat = colonnes_trouvees.get("matricule")
        col_classe = colonnes_trouvees.get("classe")
        col_annee = next(
            (v for k, v in colonnes_trouvees.items() if k.startswith("annee")),
            None,
        )

        manquantes = [
            nom for nom, col in [
                ("Matricule", col_mat),
                ("Classe", col_classe),
                ("Année scolaire", col_annee),
            ] if col is None
        ]
        if manquantes:
            QMessageBox.critical(
                self, "Colonnes manquantes",
                "Colonnes requises : Matricule, Classe, Année scolaire.\n"
                f"Manquantes : {', '.join(manquantes)}\n"
                f"Colonnes trouvées : {', '.join(map(str, df.columns))}"
            )
            return

        if df.empty:
            QMessageBox.warning(self, "Aucune donnée", "Le fichier Excel est vide.")
            return

        reply = QMessageBox.question(
            self, "Confirmation",
            f"Le fichier contient {len(df)} ligne(s).\n"
            "Les matricules avec une classe/année différentes recevront un 2e code.\n"
            "Voulez-vous continuer ?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        from services.settings_service import SettingsService
        settings_service = SettingsService(self.api_client)
        classes_dict = {
            _norm(c.get("nom")): c.get("id")
            for c in settings_service.get_classes_settings() if c.get("nom")
        }
        annees_dict = {
            _norm(y.get("libelle")): y.get("id")
            for y in settings_service.get_school_years_settings() if y.get("libelle")
        }

        # Charger tous les élèves (pagination par page) et indexer par matricule
        eleves = []
        page = 1
        limite = 500
        try:
            while True:
                reponse = self.api_client.request(
                    "GET",
                    "/api/students",
                    params={"page": page, "limit": limite},
                )
                if isinstance(reponse, dict):
                    lot = (
                        reponse.get("items")
                        or reponse.get("students")
                        or reponse.get("data")
                        or []
                    )
                elif isinstance(reponse, list):
                    lot = reponse
                else:
                    lot = []
                if not lot:
                    break
                eleves.extend(lot)
                if len(lot) < limite:
                    break
                page += 1
        except Exception as e:
            QMessageBox.critical(self, "Erreur API", f"Impossible de charger les élèves :\n{e}")
            return

        par_matricule = {}
        for e in eleves:
            mat = str(e.get("matricule") or "").strip()
            if mat:
                par_matricule[mat] = e

        crees = []
        deja_jour = []
        introuvables = []
        erreurs = []

        from PySide6.QtWidgets import QProgressDialog
        from PySide6.QtCore import Qt
        progression = QProgressDialog(
            "Importation en cours...", None, 0, len(df), self
        )
        progression.setWindowModality(Qt.WindowModal)
        progression.setMinimumDuration(0)
        progression.setValue(0)
        QApplication.processEvents()

        for index, row in df.iterrows():
            progression.setValue(index + 1)
            progression.setLabelText(
                f"Importation : {index + 1} / {len(df)}"
            )
            QApplication.processEvents()

            matricule = str(row.get(col_mat, "")).strip()
            classe_nom = str(row.get(col_classe, "")).strip()
            annee_nom = str(row.get(col_annee, "")).strip()
            ligne = index + 2

            if not matricule:
                erreurs.append(f"Ligne {ligne} : matricule vide")
                continue

            classe_id = classes_dict.get(_norm(classe_nom))
            if not classe_id:
                erreurs.append(f"Ligne {ligne} : classe '{classe_nom}' introuvable")
                continue

            annee_id = annees_dict.get(_norm(annee_nom))
            if not annee_id:
                erreurs.append(f"Ligne {ligne} : année '{annee_nom}' introuvable")
                continue

            eleve = par_matricule.get(matricule)
            if not eleve:
                introuvables.append(
                    f"Ligne {ligne} : matricule '{matricule}' introuvable en base"
                )
                continue

            eleve_id = eleve.get("id")

            # Vrifier les inscriptions existantes
            inscriptions = []
            try:
                rep = self.api_client.request(
                    "GET",
                    f"/api/students/{eleve_id}/inscriptions"
                )
                if isinstance(rep, dict):
                    inscriptions = rep.get("items") or rep.get("data") or []
                elif isinstance(rep, list):
                    inscriptions = rep
            except Exception:
                inscriptions = []

            deja_present = any(
                i.get("classe_id") == classe_id
                and i.get("school_year_id") == annee_id
                for i in inscriptions
            )
            if not inscriptions:
                deja_present = (
                    eleve.get("classe_id") == classe_id
                    and eleve.get("school_year_id") == annee_id
                )

            if deja_present:
                deja_jour.append(
                    f"Ligne {ligne} : matricule '{matricule}' déjà à jour "
                    f"({classe_nom} / {annee_nom})"
                )
                continue

            # Mise à jour -> le serveur crée automatiquement le 2e code
            try:
                self.api_client.request(
                    "PUT",
                    f"/api/students/{eleve_id}",
                    data={
                        "nom": eleve.get("nom") or "",
                        "prenom": eleve.get("prenom") or "",
                        "matricule": eleve.get("matricule") or "",
                        "classe_id": int(classe_id),
                        "school_year_id": int(annee_id),
                    },
                )
                crees.append(
                    f"Ligne {ligne} : matricule '{matricule}' -> "
                    f"2e code créé ({classe_nom} / {annee_nom})"
                )
            except Exception as e:
                erreurs.append(
                    f"Ligne {ligne} : matricule '{matricule}' -> erreur : {e}"
                )

        barre.close()

        print("=" * 60)
        print("RAPPORT IMPORT CLASSES / ANNEES SCOLAIRES")
        print("=" * 60)
        print(f"Codes créés (2e inscription) : {len(crees)}")
        for ligne in crees:
            print("  [CREE] " + ligne)
        print(f"Déjà  jour : {len(deja_jour)}")
        for ligne in deja_jour:
            print("  [OK] " + ligne)
        print(f"Matricules introuvables : {len(introuvables)}")
        for ligne in introuvables:
            print("  [INTROUVABLE] " + ligne)
        print(f"Erreurs : {len(erreurs)}")
        for ligne in erreurs:
            print("  [ERREUR] " + ligne)
        print("=" * 60)

        QMessageBox.information(
            self, "Import termin",
            f"Codes créés : {len(crees)}\n"
            f"Déjà  jour : {len(deja_jour)}\n"
            f"Introuvables : {len(introuvables)}\n"
            f"Erreurs : {len(erreurs)}\n\n"
            "Voir le rapport complet dans le terminal."
        )

        for methode in ("load_students", "refresh", "charger_eleves", "reload"):
            fn = getattr(self.student_list, methode, None)
            if callable(fn):
                try:
                    fn()
                    break
                except Exception:
                    pass

    @staticmethod
    def _normaliser_matricule(valeur):
        """Normalise un matricule : '3236.0', '03236', ' 3236 ' -> '3236'."""
        import re
        texte = str(valeur or "").strip()
        if texte.lower() in ("", "nan", "none"):
            return ""
        if texte.endswith(".0"):
            texte = texte[:-2]
        chiffres = re.sub(r"\D", "", texte)
        if chiffres:
            return str(int(chiffres))
        return texte

    def _importer_maj_naissances(self, df, col_mat, col_date, col_lieu):
        """Met à jour date_naissance et lieu_naissance des élèves
        À partir d'un Excel (Matricule, Date de Naissance, Lieu de naissance)."""
        import pandas as pd
        from PySide6.QtWidgets import QApplication

        eleves_par_matricule = {}
        if self.student_list and hasattr(self.student_list, "students"):
            for s in self.student_list.students:
                for cle in ("matricule", "id"):
                    mat = self._normaliser_matricule(s.get(cle))
                    if mat and mat not in eleves_par_matricule:
                        eleves_par_matricule[mat] = s

        if not eleves_par_matricule:
            QMessageBox.warning(
                self, "Import naissances",
                "Aucun élève chargé en mémoire.\n"
                "Ouvrez d'abord la liste des élèves."
            )
            return

        a_mettre_a_jour = []
        inchanges = []
        champs_vides = []
        introuvables = []

        for _, row in df.iterrows():
            matricule = self._normaliser_matricule(row[col_mat])
            if not matricule:
                continue

            eleve = eleves_par_matricule.get(matricule)
            if eleve is None:
                introuvables.append(matricule)
                continue

            valeur_date = row[col_date]
            if pd.isna(valeur_date):
                nouvelle_date = ""
            elif hasattr(valeur_date, "strftime"):
                nouvelle_date = valeur_date.strftime("%Y-%m-%d")
            else:
                nouvelle_date = str(valeur_date).strip()

            valeur_lieu = row[col_lieu]
            nouveau_lieu = (
                "" if pd.isna(valeur_lieu) else str(valeur_lieu).strip()
            )

            if not nouvelle_date and not nouveau_lieu:
                champs_vides.append(matricule)
                continue

            date_actuelle = str(
                eleve.get("date_naissance", "") or ""
            ).strip()[:10]
            lieu_actuel = str(
                eleve.get("lieu_naissance", "") or ""
            ).strip()

            if nouvelle_date == date_actuelle and nouveau_lieu == lieu_actuel:
                inchanges.append(matricule)
                continue

            a_mettre_a_jour.append(
                (eleve, matricule, nouvelle_date, nouveau_lieu)
            )

        if not a_mettre_a_jour:
            QMessageBox.information(
                self, "Import naissances",
                "Aucune mise à jour nécessaire.\n\n"
                f" Identiques : {len(inchanges)}\n"
                f" Champs vides : {len(champs_vides)}\n"
                f" Matricules introuvables : {len(introuvables)}"
            )
            return

        reply = QMessageBox.question(
            self, "Confirmation",
            f"{len(a_mettre_a_jour)} élève(s) à mettre à jour.\n\n"
            f" Déjà identiques : {len(inchanges)}\n"
            f" Champs vides (ignors) : {len(champs_vides)}\n"
            f" Matricules introuvables : {len(introuvables)}\n\n"
            "Appliquer les mises à jour maintenant ?",
            QMessageBox.Yes | QMessageBox.No, QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        mises_a_jour = 0
        echecs = []
        for eleve, matricule, nouvelle_date, nouveau_lieu in a_mettre_a_jour:
            data = dict(eleve)
            data["date_naissance"] = nouvelle_date
            data["lieu_naissance"] = nouveau_lieu
            # Ne pas envoyer le champ photo : l'API attend un UploadFile
            data.pop("photo", None)
            data["remove_photo"] = "false"
            data["nom"] = str(eleve.get("nom", "") or "")
            data["prenom"] = str(eleve.get("prenom", "") or "")
            try:
                self.api_client.request(
                    "PUT",
                    f"/api/students/{eleve.get('id')}",
                    data=data,
                    authenticated=True,
                )
                mises_a_jour += 1
            except Exception as e:
                echecs.append(f"{matricule} : {e}")
            QApplication.processEvents()

        if self.student_list:
            self.student_list.load_students()

        message = (
            f"Mises  jour appliques : {mises_a_jour}\n"
            f" Déjà identiques : {len(inchanges)}\n"
            f" Champs vides (ignors) : {len(champs_vides)}\n"
            f" Matricules introuvables : {len(introuvables)}"
        )
        if echecs:
            message += "\n\nÉchecs :\n" + "\n".join(echecs[:10])
        QMessageBox.information(self, "Import naissances", message)

    def import_students_photos(self):
        """Importe les photos des élèves (nom du fichier = matricule)."""
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog, QApplication, QProgressBar

        folder_path = QFileDialog.getExistingDirectory(
            self, "Sélectionner le dossier des photos"
        )
        if not folder_path:
            return

        images = [
            p for p in Path(folder_path).iterdir()
            if p.suffix.lower() in {".jpg", ".jpeg", ".png"}
        ]
        if not images:
            QMessageBox.warning(self, "Import photos", "Aucune image trouvée.")
            return

        reply = QMessageBox.question(
            self, "Import photos",
            str(len(images)) + " photo(s) trouvée(s)." + chr(10) + chr(10) + "Importer maintenant ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        barre = getattr(self.student_list, "import_progress", None)
        if barre is None:
            barre = QProgressBar()
            self.student_list.layout().addWidget(barre)
        barre.setMinimum(0)
        barre.setMaximum(len(images))
        barre.setValue(0)
        barre.setVisible(True)
        QApplication.processEvents()

        importes, introuvables, echecs = 0, [], []

        for i, img in enumerate(images, 1):
            matricule = img.stem.strip()
            barre.setValue(i)
            barre.setFormat("Photos : " + str(i) + " / " + str(len(images)))
            QApplication.processEvents()
            try:
                rep = self.api_client.request(
                    "GET", "/api/students",
                    params={"search": matricule, "limit": 10},
                )
                students = rep if isinstance(rep, list) else rep.get("items", rep.get("students", []))
                cible = next((
                    s for s in students
                    if str(s.get("matricule", "")).strip() == matricule
                ), None)
                if not cible:
                    introuvables.append(matricule)
                    continue
                mime = {".jpg": "image/jpeg", ".jpeg": "image/jpeg"}.get(img.suffix.lower(), "image/png")
                with open(img, "rb") as f:
                    self.api_client.request(
                        "PUT", "/api/students/" + str(cible["id"]),
                        data={
                            "nom": cible.get("nom", ""), 
                            "prenom": cible.get("prenom", ""), 
                            "matricule": cible.get("matricule") or "", 
                            "date_naissance": cible.get("date_naissance") or "", 
                            "lieu_naissance": cible.get("lieu_naissance") or "", 
                            "sexe": cible.get("sexe") or "", 
                            "adresse": cible.get("adresse") or "", 
                            "telephone_parent_a": cible.get("telephone_parent_a") or "", 
                            "telephone_parent_b": cible.get("telephone_parent_b") or "", 
                            "whatsapp_parent": cible.get("whatsapp_parent") or "", 
                            "etablissement_origine": cible.get("etablissement_origine") or "", 
                            "classe_id": str(cible.get("classe_id") or ""), 
                            "school_year_id": str(cible.get("school_year_id") or ""), 
                            "remove_photo": "false",
                        },
                        files={"photo": (img.name, f, mime)},
                    )
                importes += 1
            except Exception as e:
                echecs.append(matricule + " : " + str(e))

        barre.close()

        resume = (
            "Photos importees : " + str(importes) + chr(10) +
            "Matricules introuvables : " + str(len(introuvables)) + chr(10) +
            "Echecs : " + str(len(echecs))
        )
        if introuvables:
            resume += chr(10) + chr(10) + "Matricules introuvables :" + chr(10)
            resume += chr(10).join(introuvables[:20])
        if echecs:
            resume += chr(10) + chr(10) + "Erreurs :" + chr(10)
            resume += chr(10).join(echecs[:10])

        QMessageBox.information(self, "Import photos", resume)

    def export_students_to_excel(self, students):
        """Exporte la liste des élèves vers Excel."""
        import pandas as pd
        from PySide6.QtWidgets import QFileDialog

        file_path, _ = QFileDialog.getSaveFileName(
            self, "Exporter vers Excel", "liste_eleves.xlsx", "Fichiers Excel (*.xlsx)"
        )
        if not file_path:
            return

        try:
            data = []
            for student in students:
                row = {
                    "Matricule": student.get("matricule", ""),
                    "Nom": student.get("nom", ""),
                    "Prnom(s)": student.get("prenom", ""),
                    "Date de naissance": student.get("date_naissance", ""),
                    "Lieu de naissance": student.get("lieu_naissance", ""),
                    "Sexe": student.get("sexe", ""),
                    "Adresse": student.get("adresse", ""),
                    "Téléphone parent A": student.get("telephone_parent_a", ""),
                    "Téléphone parent B": student.get("telephone_parent_b", ""),
                    "WhatsApp parent": student.get("whatsapp_parent", ""),
                    "établissement d'origine": student.get("etablissement_origine", ""),
                    "Classe": self.student_list.get_class_name(student) if self.student_list else "",
                    "Année scolaire": self.student_list.get_school_year_name(student) if self.student_list else "",
                }
                data.append(row)

            df = pd.DataFrame(data)
            df.to_excel(file_path, index=False, engine="openpyxl")

            QMessageBox.information(
                self,
                "Export Excel russi",
                f"Fichier enregistré : {file_path}\nNombre d'élèves exportés : {len(students)}",
            )

        except Exception as error:
            QMessageBox.critical(
                self,
                "Erreur d'export Excel",
                f"Impossible d'exporter vers Excel.\n\n{str(error)}",
            )

    def export_students_to_pdf(self, students):
        """Aperçu de la liste, puis export PDF ou impression."""
        try:
            debut = (self.student_list.current_page - 1) * self.student_list.page_size
        except Exception:
            debut = 0
        from pathlib import Path
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image,
        )
        from PySide6.QtWidgets import (
            QDialog, QVBoxLayout, QTableWidget, QTableWidgetItem,
            QHBoxLayout, QPushButton, QFileDialog, QMessageBox, QApplication,
            QLabel,
        )
        from PySide6.QtGui import QFont
        from PySide6.QtGui import QIcon, QPixmap, QTextDocument
        from PySide6.QtCore import Qt
        from PySide6.QtPrintSupport import QPrinter, QPrintDialog

        if not students:
            QMessageBox.warning(self, "Aucune donnée", "Aucun élève à exporter.")
            return

        def photo_path(rel):
            if not rel:
                return None
            for base in (Path("uploads"), Path("../server/uploads"), Path("../server")):
                p = base / rel
                if p.exists():
                    return p
            return None

        # --- Fenêtre d'aperçu ---
        dialog = QDialog(self)
        dialog.setWindowTitle("Aperçu liste PDF")
        dialog.resize(1100, 650)
        lay = QVBoxLayout(dialog)

        classes = set()
        annees = set()
        classe_ids = set()
        for s in students:
            if self.student_list:
                classes.add(self.student_list.get_class_name(s))
                annees.add(self.student_list.get_school_year_name(s))
            classe_ids.add(s.get("classe_id"))

        enseignants = set()
        try:
            rep = self.api_client.request(
                "GET", "/api/teachers", params={"limit": 500},
            )
            teachers = (
                rep if isinstance(rep, list)
                else rep.get("items", rep.get("teachers", []))
            )
            for t_ in teachers:
                if t_.get("classe_id") in classe_ids:
                    nom_complet = str(t_.get("nom", "")).strip() + " " + str(t_.get("prenom", "")).strip()
                    if nom_complet.strip():
                        enseignants.add(nom_complet.strip())
        except Exception as e:
            pass

        pass
        pass

        titre = "ENOUMECO - LISTE DES ELEVES"
        if len(classes) == 1 and "" not in classes:
            titre = "Classe : " + list(classes)[0]
            titre_pdf = ('<font face="Times-Roman">Classe</font> : ' + list(classes)[0])

        label_titre = QLabel(titre)
        f = QFont("Segoe UI", 16, QFont.Bold)
        label_titre.setFont(f)
        label_titre.setAlignment(Qt.AlignCenter)
        lay.addWidget(label_titre)

        table = QTableWidget(len(students), 8)
        table.setHorizontalHeaderLabels([
            "N", "Photo", "Matricule", "Nom", "Prnom",
            "Date de naissance", "Lieu de naissance", "Sexe",
        ])
        for i, s in enumerate(students):
            table.setItem(i, 0, QTableWidgetItem(str(debut + i + 1)))
            item_photo = QTableWidgetItem()
            p = photo_path(s.get("photo"))
            if p:
                item_photo.setIcon(QIcon(str(p)))
            table.setItem(i, 1, item_photo)
            table.setItem(i, 2, QTableWidgetItem(str(s.get("matricule") or "")))
            table.setItem(i, 3, QTableWidgetItem(str(s.get("nom") or "")))
            table.setItem(i, 4, QTableWidgetItem(str(s.get("prenom") or "")))
            dn = str(s.get("date_naissance") or "")[:10]
            table.setItem(i, 5, QTableWidgetItem(dn))
            table.setItem(i, 6, QTableWidgetItem(str(s.get("lieu_naissance") or "")))
            table.setItem(i, 7, QTableWidgetItem(str(s.get("sexe") or "")))
        table.resizeColumnsToContents()
        lay.addWidget(table)

        label_enseignant = QLabel(
            " / ".join(e for e in enseignants if e).upper()
        )
        label_enseignant.setAlignment(Qt.AlignRight)
        lay.addWidget(label_enseignant)

        btns = QHBoxLayout()
        btn_pdf = QPushButton("Exporter PDF")
        btn_print = QPushButton("Imprimer")
        btn_fermer = QPushButton("Fermer")
        btns.addStretch()
        btns.addWidget(btn_pdf)
        btns.addWidget(btn_print)
        btns.addWidget(btn_fermer)
        lay.addLayout(btns)

        def generer_pdf(chemin):
            doc = SimpleDocTemplate(
                chemin, pagesize=A4,
                rightMargin=1 * cm, leftMargin=1 * cm,
                topMargin=1.5 * cm, bottomMargin=1.2 * cm,
            )
            styles = getSampleStyleSheet()
            style_titre = ParagraphStyle(
                "TitreClasse", parent=styles["Heading1"],
                fontSize=16, alignment=1, spaceAfter=12,
            )
            elements = []
            if len(classes) == 1 and "" not in classes:
                elements.append(Paragraph(
                    '<u><b><font face="Times-Roman">Classe</font></b></u>'
                    "<u><b> : " + list(classes)[0] + "</b></u>", style_titre
                ))
            elements.append(Spacer(1, 1 * cm))

            data = [[
                "N", "Matricules", "Noms", "Prnoms",
                "Naissances", "Lieux des naissances", "Sexes",
            ]]
            for i, s in enumerate(students):
                row = [str(debut + i + 1), str(s.get("matricule") or ""),
                       str(s.get("nom") or ""), str(s.get("prenom") or ""),
                       str(s.get("date_naissance") or "")[:10],
                       str(s.get("lieu_naissance") or ""),
                       str(s.get("sexe") or "")]
                data.append(row)

            t = Table(data, repeatRows=1, colWidths=[
                0.8 * cm, 2.0 * cm, 4 * cm, 2.2 * cm,
                2.2 * cm, 4.5 * cm, 1.1 * cm,
            ])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e40af")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                ("FONTSIZE", (0, 1), (-1, -1), 6),
                ("LEADING", (0, 1), (-1, -1), 7.5),
            ]))
            elements.append(t)
            pass
            pass
            pass
            prof = "Enseignant : " + " / ".join(
                e for e in enseignants if e
            ).upper()

            def dessiner_pied(canvas, doc_):
                canvas.saveState()
                canvas.setFont("Helvetica-Bold", 10)
                largeur_page = A4[0]
                hauteur_page = A4[1]
                if len(classes) >= 2:
                    texte = "Listes des élèves ENOUMECO"
                else:
                    texte = prof
                canvas.setFont("Helvetica-Bold", 10)
                canvas.drawRightString(
                    largeur_page - 1 * cm,
                    0.8 * cm,
                    texte,
                )
                canvas.setFont("Helvetica", 9)
                canvas.drawRightString(
                    largeur_page - 1 * cm,
                    0.8 * cm,
                    "Page " + str(canvas.getPageNumber()),
                )
                canvas.restoreState()

            doc.build(
                elements,
                onFirstPage=dessiner_pied,
                onLaterPages=dessiner_pied,
            )

        def exporter():
            chemin, _ = QFileDialog.getSaveFileName(
                dialog, "Exporter vers PDF", "liste_eleves.pdf",
                "Fichiers PDF (*.pdf)",
            )
            if not chemin:
                return
            try:
                generer_pdf(chemin)
                QMessageBox.information(
                    dialog, "Export PDF russi",
                    "Fichier enregistré : " + chemin,
                )
            except Exception as e:
                QMessageBox.critical(
                    dialog, "Erreur d'export PDF", str(e)
                )

        def imprimer():
            try:
                import tempfile
                tmp = tempfile.NamedTemporaryFile(
                    suffix=".pdf", delete=False
                )
                tmp.close()
                generer_pdf(tmp.name)
                QPrinter(QPrinter.HighResolution)
                printer = QPrinter()
                dlg = QPrintDialog(printer, dialog)
                if dlg.exec() == QPrintDialog.Accepted:
                    doc = QTextDocument()
                    doc.setHtml(
                        "<h3>" + titre + "</h3>"
                        + "Liste de " + str(len(students)) + " élève(s)"
                    )
                    doc.print_(printer)
                os.remove(tmp.name)
            except Exception as e:
                QMessageBox.critical(dialog, "Erreur d'impression", str(e))

        btn_pdf.clicked.connect(exporter)
        btn_print.clicked.connect(imprimer)
        btn_fermer.clicked.connect(dialog.reject)
        dialog.exec()


    def logout(self):
        reply = QMessageBox.question(
            self,
            "Dconnexion",
            "Voulez-vous vraiment vous déconnecter ?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return

        try:
            self.api_client.logout()
        except AttributeError:
            self.api_client.token = None

        self.clear_session_views()

        if self.login_view is not None:
            self.login_view.clear_fields()

        self.stack.setCurrentWidget(self.login_view)

    def clear_session_views(self):
        """Détruit les vues contenant des données de session."""
        views = [
            "student_list",
            "student_form",
            "payment_form",
            "settings_view",
            "evaluation_view",
            "bulletin_view",
        ]

        for view_name in views:
            view = getattr(self, view_name, None)
            if view is None:
                continue

            try:
                self.stack.removeWidget(view)
                view.deleteLater()
            except Exception:
                pass

            setattr(self, view_name, None)

    # ==========================================================
    # FERMETURE
    # ==========================================================

    def closeEvent(self, event):
        threads = [self.user_thread]
        for thread in threads:
            if self.is_thread_running(thread):
                thread.requestInterruption()
                thread.wait(2000)

        try:
            self.api_client.close()
        except Exception:
            pass

        event.accept()


# ==============================================================
# LANCEMENT
# ==============================================================

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    window = MainWindow()
    window.showMaximized()

    sys.exit(app.exec())


