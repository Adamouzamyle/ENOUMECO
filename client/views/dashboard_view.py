# -*- coding: utf-8 -*-


from __future__ import annotations


from pathlib import Path
from typing import Any, Callable, Dict, Optional


from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QSpacerItem,
    QVBoxLayout,
    QWidget,
    QScrollArea,
)



class DashboardView(QWidget):
    """Tableau de bord principal d'ENOUMECO."""


    # ==========================================================
    # SIGNAUX
    # ==========================================================


    scolarite_clicked = Signal()
    caisse_clicked = Signal()
    comptabilite_clicked = Signal()
    personnel_clicked = Signal()
    paie_clicked = Signal()
    administration_clicked = Signal()
    bulletins_clicked = Signal()
    logout_clicked = Signal()
    maintenance_clicked = Signal()
    avancement_ecolage_clicked = Signal()
    evaluation_ponctualites_clicked = Signal()
    recouvrement_clicked = Signal()
    devoirs_scolaires_clicked = Signal()


    # ==========================================================
    # INITIALISATION
    # ==========================================================


    def __init__(
        self,
        user_info: Optional[Dict[str, Any]] = None,
        parent: Optional[QWidget] = None,
        permissions: Optional[Dict[str, Any]] = None,
    ):
        super().__init__(parent)


        self.user_info = user_info or {}
        self.permissions = permissions or {}
        self.stat_values = {
            "Avancement d'Ecolage": "",
            "Recettes": "",
            "Personnel": "",
            "Paiements": "",
        }
        self.stat_labels: Dict[str, QLabel] = {}


        self.init_ui()


    # ==========================================================
    # INTERFACE
    # ==========================================================


    def init_ui(self):
        self.setObjectName("dashboard")
        self.setMinimumSize(1100, 700)


        self.setStyleSheet(
            """
            QWidget#dashboard {
                background-color: #f4f7fb;
            }


            QLabel {
                font-family: "Segoe UI";
            }


            QFrame#sidebar {
                background-color: #102a43;
                border: none;
            }


            QLabel#appTitle {
                color: white;
                font-size: 20px;
                font-weight: 700;
            }


            QLabel#appSubtitle {
                color: #bcccdc;
                font-size: 11px;
                padding-top: 4px;
            }


            QLabel#menuTitle {
                color: #829ab1;
                font-size: 10px;
                font-weight: 700;
            }


            QPushButton#menuButton {
                background-color: transparent;
                color: #d9e2ec;
                border: none;
                border-radius: 6px;
                padding: 10px 12px;
                text-align: left;
                font-size: 13px;
                font-weight: 600;
            }


            QPushButton#menuButton:hover {
                background-color: #243b53;
                color: white;
            }


            QPushButton#menuButton:pressed {
                background-color: #334e68;
            }


            QPushButton#logoutButton {
                background-color: #243b53;
                color: #f8fafc;
                border: none;
                border-radius: 6px;
                padding: 10px;
                font-size: 12px;
                font-weight: 600;
            }


            QPushButton#logoutButton:hover {
                background-color: #334e68;
            }


            QFrame#topbar {
                background-color: white;
                border: none;
                border-bottom: 1px solid #d9e2ec;
            }


            QLabel#welcomeTitle {
                color: #102a43;
                font-size: 22px;
                font-weight: 700;
            }


            QLabel#welcomeSubtitle {
                color: #627d98;
                font-size: 12px;
            }


            QLabel#userBadge {
                background-color: #e6f0ff;
                color: #174ea6;
                border-radius: 16px;
                padding: 7px 12px;
                font-size: 12px;
                font-weight: 600;
            }


            QFrame#statCard {
                background-color: white;
                border: 1px solid #e6edf5;
                border-radius: 10px;
            }


            QLabel#statTitle {
                color: #627d98;
                font-size: 11px;
                font-weight: 600;
            }


            QLabel#statValue {
                color: #102a43;
                font-size: 22px;
                font-weight: 700;
            }


            QFrame#moduleCard {
                background-color: white;
                border: 1px solid #e6edf5;
                border-radius: 10px;
            }


            QFrame#moduleCard:hover {
                border: 1px solid #9fb3c8;
            }


            QLabel#moduleIcon {
                background-color: #eaf2ff;
                color: #1f5faa;
                border-radius: 8px;
                font-size: 20px;
                font-weight: 700;
            }


            QLabel#moduleTitle {
                color: #102a43;
                font-size: 14px;
                font-weight: 700;
            }


            QLabel#moduleDescription {
                color: #627d98;
                font-size: 11px;
            }


            QPushButton#moduleButton {
                background-color: transparent;
                border: none;
                color: #1f5faa;
                font-size: 11px;
                font-weight: 700;
                padding: 4px;
            }


            QPushButton#moduleButton:hover {
                color: #174ea6;
            }


            QFrame#infoCard {
                background-color: white;
                border: 1px solid #e6edf5;
                border-radius: 10px;
            }


            QLabel#sectionTitle {
                color: #102a43;
                font-size: 16px;
                font-weight: 700;
            }


            QLabel#infoText {
                color: #627d98;
                font-size: 12px;
            }
            """
        )


        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)


        sidebar = self.create_sidebar()
        main_layout.addWidget(sidebar)


        content = self.create_content()
        main_layout.addWidget(content, 1)


    # ==========================================================
    # SIDEBAR
    # ==========================================================



    def _module_autorise(self, module: str) -> bool:
        permissions = self.permissions or {}
        if permissions.get("acces_complet"):
            return True
        return module in (permissions.get("modules") or [])

    def _onglet_autorise(self, module: str, onglet: str) -> bool:
        permissions = self.permissions or {}
        if permissions.get("acces_complet"):
            return True
        onglets = permissions.get("onglets") or {}
        return onglet in (onglets.get(module) or [])

    def _logo_module(self) -> QLabel:
        label = QLabel()
        label.setAlignment(Qt.AlignCenter)
        logo_path = (
            Path(__file__).resolve().parent.parent
            / "assets"
            / "images"
            / "logo Enoumeco.png"
        )
        if logo_path.is_file():
            pixmap = QPixmap(str(logo_path))
            label.setPixmap(
                pixmap.scaled(
                    120, 40,
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
            )
        else:
            label.setText("ENOUMECO")
        label.setToolTip("Module non autorise pour cet utilisateur")
        return label
    def create_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)


        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(15, 20, 15, 15)
        layout.setSpacing(6)


        app_title = QLabel("ENOUMECO")
        app_title.setObjectName("appTitle")
        app_title.setAlignment(Qt.AlignCenter)
        layout.addWidget(app_title)


        logo_label = self.create_logo()
        layout.addWidget(logo_label)

        badge = QLabel(
            "Matricule : "
            + str(
                self.user_info.get("matricule")
                or self.user_info.get("username")
                or "—"
            )
        )
        badge.setObjectName("badgeMatricule")
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            "background-color: #1a7a2e; color: white;"
            "padding: 6px; border-radius: 8px;"
            "font-weight: 700;"
        )
        layout.addWidget(badge)


        app_subtitle = QLabel(
            "Gestion d'établissement scolaire"
        )
        app_subtitle.setObjectName("appSubtitle")
        app_subtitle.setAlignment(Qt.AlignCenter)
        app_subtitle.setWordWrap(True)
        layout.addWidget(app_subtitle)


        layout.addSpacing(20)


        menu_title = QLabel("MENU PRINCIPAL")
        menu_title.setObjectName("menuTitle")
        layout.addWidget(menu_title)
        layout.addSpacing(6)


        menu_items = [
            (
                "🎓 Scolarité",
                self.scolarite_clicked,
                "Scolarité",
            ),
            (
                "🛍️ Boutique Scolaire",
                self.caisse_clicked,
                "Boutique Scolaire",
            ),
            (
                "💰 Comptabilité",
                self.comptabilite_clicked,
                "Comptabilité",
            ),
            (
                "📥 Recouvrement",
                self.recouvrement_clicked,
                "Recouvrement",
            ),
            (
                "💼 Paie",
                self.paie_clicked,
                "Paie",
            ),
            (
                "⚙️ Administration",
                self.administration_clicked,
                "Administration",
            ),
        ]


        for text, signal, module in menu_items:
            if self._module_autorise(module):
                button = self.create_menu_button(text)
                button.clicked.connect(
                    lambda checked=False,
                    selected_signal=signal:
                    selected_signal.emit()
                )
                layout.addWidget(button)
            else:
                layout.addWidget(self._logo_module())


        layout.addItem(
            QSpacerItem(
                20,
                20,
                QSizePolicy.Minimum,
                QSizePolicy.Expanding,
            )
        )


        logout_button = QPushButton(
            "Déconnexion"
        )
        logout_button.setObjectName("logoutButton")
        logout_button.setCursor(
            Qt.PointingHandCursor
        )
        logout_button.clicked.connect(
            self.logout_clicked.emit
        )
        layout.addWidget(logout_button)


        return sidebar


    def create_logo(self) -> QLabel:
        logo_label = QLabel()
        logo_label.setAlignment(Qt.AlignCenter)
        logo_label.setFixedHeight(90)


        base_path = Path(__file__).resolve().parent.parent
        logo_path = (
            base_path
            / "assets"
            / "images"
            / "logo Enoumeco.png"
        )


        if not logo_path.is_file():
            logo_label.setText(
                "Logo indisponible"
            )
            logo_label.setStyleSheet(
                "color: #bcccdc;"
            )
            return logo_label


        pixmap = QPixmap(str(logo_path))


        if pixmap.isNull():
            logo_label.setText(
                "Logo indisponible"
            )
            logo_label.setStyleSheet(
                "color: #bcccdc;"
            )
            return logo_label


        scaled_pixmap = pixmap.scaled(
            80,
            80,
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation,
        )


        logo_label.setPixmap(scaled_pixmap)


        return logo_label


    def create_menu_button(
        self,
        text: str,
    ) -> QPushButton:
        button = QPushButton(text)
        button.setObjectName("menuButton")
        button.setCursor(
            Qt.PointingHandCursor
        )
        button.setMinimumHeight(38)
        button.setMaximumHeight(38)


        return button


    # ==========================================================
    # CONTENU PRINCIPAL
    # ==========================================================


    def create_content(self) -> QWidget:
        content = QWidget()


        layout = QVBoxLayout(content)
        layout.setContentsMargins(
            25,
            20,
            25,
            20,
        )
        layout.setSpacing(15)


        topbar = self.create_topbar()
        layout.addWidget(topbar)


        # Stats
        stats_layout = QHBoxLayout()
        stats_layout.setSpacing(12)


        stats = [
            ("Avancement d'Ecolage", "", "📊"),
            ("Évaluation des Ponctualités", "", "📝"),
            ("Recouvrement", "", "📥"),
            ("Devoirs Scolaires", "", "📚"),
        ]


        for title, value, icon in stats:
            if not (
                self._module_autorise(title)
                or (title == "Devoirs Scolaires" and self._module_autorise("Devoirs Scolaires"))
            ):
                continue
            clic = (
                self.recouvrement_clicked.emit
                if title == "Recouvrement" else None
            )
            card = self.create_stat_card(
                title,
                value,
                icon,
                clic,
            )
            if title == "\u00c9valuation des Ponctualit\u00e9s":
                card.setCursor(Qt.PointingHandCursor)
                card.mousePressEvent = (
                    lambda event, s=self:
                    s.evaluation_ponctualites_clicked.emit()
                )
            if title == "Devoirs Scolaires":
                card.setCursor(Qt.PointingHandCursor)
                card.mousePressEvent = (
                    lambda event, s=self:
                    s.devoirs_scolaires_clicked.emit()
                )
            if title == "Avancement d'Ecolage":
                card.setCursor(Qt.PointingHandCursor)
                card.mousePressEvent = (
                    lambda event, s=self:
                    s.avancement_ecolage_clicked.emit()
                )
            stats_layout.addWidget(card)


        layout.addLayout(stats_layout)


        # Titre modules
        modules_title = QLabel(
            "Modules de gestion"
        )
        modules_title.setObjectName(
            "sectionTitle"
        )
        layout.addWidget(modules_title)


        # Grille des modules - 3 colonnes
        modules_grid = QGridLayout()
        modules_grid.setHorizontalSpacing(12)
        modules_grid.setVerticalSpacing(12)


        modules = [
            (
                "🎓",
                "Scolarité",
                "élèves, classes et inscriptions",
                self.scolarite_clicked,
            ),
            (
                "🛍️",
                "Boutique Scolaire",
                "Ventes et gestion de stock",
                self.caisse_clicked,
            ),
            (
                "💰",
                "Comptabilité",
                "Recettes, dépenses et bilan",
                self.comptabilite_clicked,
            ),
            (
                "🚌",
                "Transport",
                "Abonnements, paiements et bus",
                self.personnel_clicked,
            ),
            (
                "💼",
                "Paie",
                "Salaires et bulletins",
                self.paie_clicked,
            ),
            (
                "🛡️",
                "Administration",
                "Paramètres et utilisateurs",
                self.administration_clicked,
            ),
        ]


        for index, (
            icon,
            title,
            description,
            signal,
        ) in enumerate(modules):
            row = index // 3
            column = index % 3


            if self._module_autorise(title):
                card = self.create_module_card(
                    icon,
                    title,
                    description,
                    signal.emit,
                )
                modules_grid.addWidget(
                    card,
                    row,
                    column,
                )
            else:
                modules_grid.addWidget(
                    self._logo_module(),
                    row,
                    column,
                )


        layout.addLayout(modules_grid)


        info_card = self.create_info_card()
        layout.addWidget(info_card)


        layout.addStretch()


        return content


    def create_topbar(self) -> QFrame:
        topbar = QFrame()
        topbar.setObjectName("topbar")
        topbar.setFixedHeight(70)


        layout = QHBoxLayout(topbar)
        layout.setContentsMargins(
            15,
            8,
            15,
            8,
        )


        title_layout = QVBoxLayout()
        title_layout.setSpacing(2)


        welcome_title = QLabel(
            "Tableau de bord"
        )
        welcome_title.setObjectName(
            "welcomeTitle"
        )


        welcome_subtitle = QLabel(
            "Vue générale de votre établissement"
        )
        welcome_subtitle.setObjectName(
            "welcomeSubtitle"
        )


        title_layout.addWidget(
            welcome_title
        )
        title_layout.addWidget(
            welcome_subtitle
        )


        layout.addLayout(title_layout)
        layout.addStretch()


        full_name = self.user_info.get(
            "full_name",
            self.user_info.get(
                "username",
                "Utilisateur",
            ),
        )


        role = self.user_info.get(
            "role",
            "Utilisateur",
        )


        user_badge = QLabel(
            f"{full_name} — {role}"
        )
        user_badge.setObjectName(
            "userBadge"
        )


        maintenance_button = QPushButton("🛠 Maintenance")
        maintenance_button.setCursor(Qt.PointingHandCursor)
        maintenance_button.setStyleSheet(
            "QPushButton {background-color: #fff7ed; color: #9a3412; "
            "border: 1px solid #fdba74; border-radius: 8px; "
            "padding: 8px 14px; font-size: 12px; font-weight: 600;}"
            "QPushButton:hover {background-color: #ffedd5;}"
        )
        maintenance_button.clicked.connect(
            self.maintenance_clicked.emit
        )
        if self._onglet_autorise("Administration", "Maintenance"):
            layout.addWidget(maintenance_button)
        layout.addSpacing(8)


        layout.addWidget(user_badge)


        return topbar


    # ==========================================================
    # CARTES STATISTIQUES
    # ==========================================================


    def create_stat_card(
        self,
        title: str,
        value: str,
        icon: str,
        on_click=None,
    ) -> QFrame:
        card = QFrame()
        card.setObjectName("statCard")
        card.setMinimumHeight(95)
        card.setMaximumHeight(95)
        if on_click is not None:
            card.setCursor(Qt.PointingHandCursor)
            card.mousePressEvent = (
                lambda event, cb=on_click: cb()
            )


        layout = QHBoxLayout(card)
        layout.setContentsMargins(
            12,
            12,
            12,
            12,
        )
        layout.setSpacing(10)


        icon_label = QLabel(icon)
        icon_label.setAlignment(Qt.AlignCenter)
        icon_label.setFixedSize(42, 42)
        icon_label.setStyleSheet(
            "background-color: #eaf2ff; "
            "border-radius: 8px; "
            "font-size: 20px;"
        )


        layout.addWidget(icon_label)


        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)


        title_label = QLabel(title)
        title_label.setObjectName(
            "statTitle"
        )


        value_label = QLabel(str(value))
        value_label.setObjectName(
            "statValue"
        )


        self.stat_labels[title] = value_label


        text_layout.addWidget(title_label)
        text_layout.addWidget(value_label)


        layout.addLayout(text_layout)


        return card


    def set_stat_value(
        self,
        title: str,
        value: Any,
    ):
        label = self.stat_labels.get(title)


        if label is not None:
            label.setText(str(value))


    def update_statistics(
        self,
        *,
        students: Any = None,
        revenue: Any = None,
        staff: Any = None,
        payments: Any = None,
    ):
        values = {
            "Avancement d'Ecolage": students,
            "\u00c9valuation des Ponctualit\u00e9s": revenue,
            "Personnel": staff,
            "Paiements": payments,
        }


        for title, value in values.items():
            if value is not None:
                self.set_stat_value(
                    title,
                    value,
                )


    # ==========================================================
    # CARTE MODULE
    # ==========================================================


    def create_module_card(
        self,
        icon: str,
        title: str,
        description: str,
        callback: Callable[[], None],
    ) -> QFrame:
        card = QFrame()
        card.setObjectName(
            "moduleCard"
        )
        card.setMinimumHeight(135)
        card.setMaximumHeight(135)


        layout = QVBoxLayout(card)
        layout.setContentsMargins(
            12,
            12,
            12,
            10,
        )
        layout.setSpacing(6)


        top_layout = QHBoxLayout()
        top_layout.setSpacing(10)


        icon_label = QLabel(icon)
        icon_label.setObjectName(
            "moduleIcon"
        )
        icon_label.setAlignment(
            Qt.AlignCenter
        )
        icon_label.setFixedSize(42, 42)


        top_layout.addWidget(icon_label)


        title_layout = QVBoxLayout()
        title_layout.setSpacing(2)


        title_label = QLabel(title)
        title_label.setObjectName(
            "moduleTitle"
        )


        description_label = QLabel(
            description
        )
        description_label.setObjectName(
            "moduleDescription"
        )
        description_label.setWordWrap(True)


        title_layout.addWidget(title_label)
        title_layout.addWidget(
            description_label
        )


        top_layout.addLayout(title_layout)
        top_layout.addStretch()


        layout.addLayout(top_layout)
        layout.addStretch()


        open_button = QPushButton(
            "Ouvrir ?"
        )
        open_button.setObjectName(
            "moduleButton"
        )
        open_button.setCursor(
            Qt.PointingHandCursor
        )
        open_button.setFixedHeight(26)
        open_button.clicked.connect(
            callback
        )


        layout.addWidget(open_button)


        return card


    # ==========================================================
    # CARTE INFORMATION
    # ==========================================================


    def create_info_card(self) -> QFrame:
        info_card = QFrame()
        info_card.setObjectName(
            "infoCard"
        )


        layout = QVBoxLayout(info_card)
        layout.setContentsMargins(
            15,
            14,
            15,
            14,
        )
        layout.setSpacing(5)


        info_title = QLabel(
            "Bienvenue dans ENOUMECO"
        )
        info_title.setObjectName(
            "sectionTitle"
        )


        info_text = QLabel(
            "Utilisez le menu principal pour accéder "
            "aux différents modules de gestion de "
            "votre établissement."
        )
        info_text.setObjectName(
            "infoText"
        )
        info_text.setWordWrap(True)


        layout.addWidget(info_title)
        layout.addWidget(info_text)


        return info_card


