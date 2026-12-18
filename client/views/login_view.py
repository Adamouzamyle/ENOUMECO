# -*- coding: utf-8 -*-

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)


class LogoWidget(QLabel):
    """Widget affichant le logo ENOUMECO."""

    def __init__(
        self,
        logo_path: str,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)

        self.logo_path = logo_path
        self.original_pixmap = QPixmap(logo_path)

        self.setFixedSize(270, 270)
        self.setAlignment(Qt.AlignCenter)
        self.setStyleSheet(
            "background: transparent;"
        )

        self.update_pixmap()

    def update_pixmap(self):
        if self.original_pixmap.isNull():
            return

        scaled_pixmap = self.original_pixmap.scaled(
            255,
            255,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )

        self.setPixmap(scaled_pixmap)


class LoginView(QWidget):
    """Écran de connexion de l'application ENOUMECO."""

    login_success = Signal(dict)

    def __init__(
        self,
        api_client,
        logo_path: Optional[str] = None,
        icon_path: Optional[str] = None,
        parent: Optional[QWidget] = None,
    ):
        super().__init__(parent)

        self.api_client = api_client
        self.logo_path = (
            Path(logo_path)
            if logo_path
            else self.default_logo_path()
        )
        self.icon_path = (
            Path(icon_path)
            if icon_path
            else None
        )

        self.setWindowTitle(
            "ENOUMECO - Connexion"
        )
        self.setMinimumSize(1000, 600)

        if self.icon_path and self.icon_path.is_file():
            self.setWindowIcon(
                QIcon(str(self.icon_path))
            )

        self.setup_ui()

    # ==========================================================
    # CHEMINS
    # ==========================================================

    @staticmethod
    def default_logo_path() -> Path:
        """
        Cherche le logo dans plusieurs emplacements
        afin de fonctionner depuis différents points de lancement.
        """

        import sys
        current_file = Path(__file__).resolve()

        candidates = [
            Path(getattr(sys, "_MEIPASS",
                         current_file.parent.parent))
            / "assets" / "images"
            / "logo Enoumeco.png",

            current_file.parent.parent
            / "assets"
            / "images"
            / "logo Enoumeco.png",

            current_file.parent
            / "assets"
            / "images"
            / "logo Enoumeco.png",

            Path.cwd()
            / "assets"
            / "images"
            / "logo Enoumeco.png",
        ]

        for candidate in candidates:
            if candidate.is_file():
                return candidate

        return candidates[0]

    # ==========================================================
    # INTERFACE
    # ==========================================================

    def setup_ui(self):
        self.setStyleSheet(
            """
            QWidget {
                font-family: "Segoe UI";
            }

            QFrame#leftPanel {
                background-color: #FFFFFF;
                border: none;
            }

            QFrame#rightPanel {
                background-color: #F8FAFC;
                border: none;
            }

            QLabel#titleLabel {
                color: #D4AF37;
                background: transparent;
                padding: 0px;
                margin: 0px;
            }

            QLabel#descriptionLabel {
                color: #0B4EA2;
                background: transparent;
                font-size: 15px;
                font-weight: 500;
                padding: 5px 15px;
            }

            QLabel#loginTitle {
                color: #0B4EA2;
                font-size: 30px;
                font-weight: bold;
                background: transparent;
            }

            QLabel#loginSubtitle {
                color: #64748B;
                font-size: 14px;
                background: transparent;
            }

            QLabel#fieldLabel {
                color: #1E293B;
                font-size: 14px;
                font-weight: 600;
                background: transparent;
            }

            QLineEdit#loginInput {
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                padding: 0 15px;
                font-size: 14px;
                color: #1E293B;
                background: #FFFFFF;
            }

            QLineEdit#loginInput:focus {
                border: 2px solid #0B4EA2;
            }

            QPushButton#loginButton {
                background-color: #0B4EA2;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 15px;
                font-weight: bold;
                padding: 0 20px;
            }

            QPushButton#loginButton:hover {
                background-color: #083B7A;
            }

            QPushButton#loginButton:pressed {
                background-color: #062F61;
            }

            QPushButton#loginButton:disabled {
                background-color: #94A3B8;
            }

            QLabel#errorLabel {
                color: #DC2626;
                font-size: 13px;
                background: transparent;
                padding: 5px;
            }
            """
        )

        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(
            0,
            0,
            0,
            0,
        )
        main_layout.setSpacing(0)

        left_panel = self.create_left_panel()
        right_panel = self.create_right_panel()

        main_layout.addWidget(left_panel, 1)
        main_layout.addWidget(right_panel, 1)

    def create_left_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("leftPanel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(
            45,
            30,
            45,
            30,
        )
        layout.setSpacing(10)
        layout.setAlignment(Qt.AlignCenter)

        title_label = QLabel("ENOUMECO")
        title_label.setObjectName("titleLabel")
        title_label.setAlignment(Qt.AlignCenter)

        title_font = QFont(
            "Baskerville Old Face",
            60,
        )
        title_font.setBold(True)
        title_label.setFont(title_font)

        layout.addWidget(title_label)
        layout.addSpacing(5)

        if self.logo_path.is_file():
            logo_widget = LogoWidget(
                str(self.logo_path)
            )
        else:
            logo_widget = self.create_fallback_logo()

        layout.addWidget(
            logo_widget,
            alignment=Qt.AlignCenter,
        )
        layout.addSpacing(5)

        description_label = QLabel(
            "Gestionnaire des activités de "
            "l'établissement ENOUMECO"
        )
        description_label.setObjectName(
            "descriptionLabel"
        )
        description_label.setAlignment(
            Qt.AlignCenter
        )
        description_label.setWordWrap(True)
        description_label.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Preferred,
        )

        layout.addWidget(description_label)

        return panel

    @staticmethod
    def create_fallback_logo() -> QLabel:
        label = QLabel("ENOUMECO")
        label.setFixedSize(270, 270)
        label.setAlignment(Qt.AlignCenter)
        label.setStyleSheet(
            """
            QLabel {
                color: #0B4EA2;
                font-size: 28px;
                font-weight: bold;
                background: transparent;
            }
            """
        )
        return label

    def create_right_panel(self) -> QFrame:
        panel = QFrame()
        panel.setObjectName("rightPanel")

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(
            70,
            50,
            70,
            50,
        )
        layout.setSpacing(18)
        layout.setAlignment(Qt.AlignCenter)

        login_title = QLabel("Connexion")
        login_title.setObjectName("loginTitle")
        login_title.setAlignment(Qt.AlignCenter)

        login_subtitle = QLabel(
            "Connectez-vous pour accéder à "
            "votre espace de gestion"
        )
        login_subtitle.setObjectName(
            "loginSubtitle"
        )
        login_subtitle.setAlignment(
            Qt.AlignCenter
        )
        login_subtitle.setWordWrap(True)

        layout.addWidget(login_title)
        layout.addWidget(login_subtitle)
        layout.addSpacing(10)

        username_label = QLabel(
            "Nom d'utilisateur"
        )
        username_label.setObjectName("fieldLabel")

        self.username_input = QLineEdit()
        self.username_input.setObjectName(
            "loginInput"
        )
        self.username_input.setPlaceholderText(
            "Entrez votre nom d'utilisateur"
        )
        self.username_input.setMinimumHeight(48)

        password_label = QLabel("Mot de passe")
        password_label.setObjectName(
            "fieldLabel"
        )

        self.password_input = QLineEdit()
        self.password_input.setObjectName(
            "loginInput"
        )
        self.password_input.setPlaceholderText(
            "Entrez votre mot de passe"
        )
        self.password_input.setEchoMode(
            QLineEdit.Password
        )
        self.password_input.setMinimumHeight(48)

        self.login_button = QPushButton(
            "Se connecter"
        )
        self.login_button.setObjectName(
            "loginButton"
        )
        self.login_button.setMinimumHeight(50)
        self.login_button.setCursor(
            Qt.PointingHandCursor
        )

        self.error_label = QLabel()
        self.error_label.setObjectName(
            "errorLabel"
        )
        self.error_label.setAlignment(
            Qt.AlignCenter
        )
        self.error_label.setWordWrap(True)
        self.error_label.hide()

        layout.addWidget(username_label)
        layout.addWidget(self.username_input)
        fonction_label = QLabel("Fonction")
        fonction_label.setObjectName("fieldLabel")
        self.champ_fonction = QLineEdit()
        self.champ_fonction.setReadOnly(True)
        self.champ_fonction.setPlaceholderText(
    "Fonction / service affecté"
)
        self.champ_fonction.setMinimumHeight(48)
        layout.addWidget(fonction_label)
        layout.addWidget(self.champ_fonction)
        self.username_input.editingFinished.connect(
            self._afficher_fonction
        )

        layout.addWidget(password_label)
        layout.addWidget(self.password_input)

        password_row = QHBoxLayout()
        password_row.setSpacing(6)
        password_row.addWidget(self.password_input)

        self.btn_oeil = QPushButton("👁")
        self.btn_oeil.setFixedWidth(48)
        self.btn_oeil.setMinimumHeight(48)
        self.btn_oeil.setCursor(Qt.PointingHandCursor)
        self.btn_oeil.setCheckable(True)
        self.btn_oeil.setToolTip("Afficher / masquer le mot de passe")
        self.btn_oeil.toggled.connect(self._basculer_mdp)
        password_row.addWidget(self.btn_oeil)

        layout.addLayout(password_row)

        layout.addSpacing(8)
        layout.addWidget(self.login_button)
        layout.addWidget(self.error_label)

        self.login_button.clicked.connect(
            self.handle_login
        )

        self.username_input.returnPressed.connect(
            self.focus_password
        )

        self.password_input.returnPressed.connect(
            self.handle_login
        )

        return panel

    # ==========================================================
    # CONNEXION
    # ==========================================================

    def focus_password(self):
        self.password_input.setFocus()

    def _basculer_mdp(self, afficher: bool):
        if afficher:
            self.password_input.setEchoMode(QLineEdit.Normal)
            self.btn_oeil.setText("🙈")
        else:
            self.password_input.setEchoMode(QLineEdit.Password)
            self.btn_oeil.setText("👁")

    def _afficher_fonction(self):
        matricule = self.username_input.text().strip()
        self.champ_fonction.clear()
        if not matricule:
            return
        try:
            infos = self.api_client.request(
                "GET",
                "/api/auth/fonction?matricule="
                + matricule,
                authenticated=False,
            )
            self.champ_fonction.setText(
                str(infos.get("fonction") or "")
            )
        except Exception:
            pass

    def handle_login(self):
        username = (
            self.username_input.text().strip()
        )
        password = self.password_input.text()

        self.hide_error()

        if not username:
            self.show_error(
                "Veuillez saisir votre nom "
                "d'utilisateur."
            )
            self.username_input.setFocus()
            return

        if not password:
            self.show_error(
                "Veuillez saisir votre mot de passe."
            )
            self.password_input.setFocus()
            return

        self.set_loading(True)

        try:
            login_data = self.api_client.login(
                username=username,
                password=password,
            )

            try:
                user = (
                    self.api_client
                    .get_current_user()
                )
            except Exception:
                user = login_data

            self.login_success.emit(
                user or login_data
            )

        except Exception as error:
            self.show_error(
                self.get_login_error_message(
                    str(error)
                )
            )

        finally:
            self.set_loading(False)

    def set_loading(self, loading: bool):
        self.login_button.setEnabled(
            not loading
        )

        self.username_input.setEnabled(
            not loading
        )
        self.password_input.setEnabled(
            not loading
        )

        self.login_button.setText(
            "Connexion en cours..."
            if loading
            else "Se connecter"
        )

    # ==========================================================
    # ERREURS
    # ==========================================================

    def show_error(self, message: str):
        self.error_label.setText(message)
        self.error_label.show()

    def hide_error(self):
        self.error_label.clear()
        self.error_label.hide()

    @staticmethod
    def get_login_error_message(
        error: str,
    ) -> str:
        error_lower = error.lower()

        if "401" in error_lower:
            return (
                "Nom d'utilisateur ou mot de passe "
                "incorrect."
            )

        if "403" in error_lower:
            return (
                "Accès refusé. Vous n'êtes pas autorisé "
                "à vous connecter."
            )

        if "404" in error_lower:
            return (
                "Service de connexion introuvable."
            )

        if (
            "timeout" in error_lower
            or "timed out" in error_lower
        ):
            return (
                "Le serveur ne répond pas. "
                "Vérifiez votre connexion."
            )

        if (
            "connect" in error_lower
            or "connection" in error_lower
            or "connexion" in error_lower
            or "impossible de joindre" in error_lower
        ):
            return (
                "Impossible de contacter le serveur. "
                "Vérifiez que le serveur ENOUMECO "
                "est démarré."
            )

        return (
            "Échec de la connexion. "
            "Veuillez vérifier vos identifiants."
        )

    # ==========================================================
    # NETTOYAGE
    # ==========================================================

    def clear_fields(self):
        self.username_input.clear()
        self.password_input.clear()
        self.hide_error()
        self.username_input.setFocus()


