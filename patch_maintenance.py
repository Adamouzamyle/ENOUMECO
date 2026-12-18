from pathlib import Path
import py_compile

dashboard = Path("client/views/dashboard_view.py")
main = Path("client/main.py")
s = dashboard.read_text(encoding="utf-8")
m = main.read_text(encoding="utf-8")

if "maintenance_clicked = Signal()" not in s:
    s = s.replace(
        "    logout_clicked = Signal()\n",
        "    logout_clicked = Signal()\n    maintenance_clicked = Signal()\n",
        1,
    )

bloc = '''        maintenance_button = QPushButton("🛠 Maintenance")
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
        layout.addWidget(maintenance_button)
        layout.addSpacing(8)


        layout.addWidget(user_badge)'''

if "maintenance_button" not in s:
    s = s.replace(
        "        layout.addWidget(user_badge)",
        bloc,
        1,
    )

if "self.dashboard.maintenance_clicked" not in m:
    m = m.replace(
        "        self.dashboard.logout_clicked.connect(self.logout)\n",
        "        self.dashboard.logout_clicked.connect(self.logout)\n"
        "        self.dashboard.maintenance_clicked.connect(\n"
        "            self.ouvrir_maintenance\n"
        "        )\n",
        1,
    )

methode = '''    def ouvrir_maintenance(self):
        try:
            from pathlib import Path
            from views.maintenance_view import MaintenanceDialog

            racine = Path(__file__).resolve().parents[1]
            dialogue = MaintenanceDialog(racine, self)
            dialogue.exec()
        except Exception as error:
            QMessageBox.critical(
                self, "Maintenance",
                "Impossible d'ouvrir la maintenance.\\n\\n"
                + str(error),
            )

    def go_to_dashboard(self):'''

if "def ouvrir_maintenance" not in m:
    m = m.replace(
        "    def go_to_dashboard(self):",
        methode,
        1,
    )

dashboard.write_text(s, encoding="utf-8")
main.write_text(m, encoding="utf-8")
py_compile.compile(str(dashboard), doraise=True)
py_compile.compile(str(main), doraise=True)
py_compile.compile("client/views/maintenance_view.py", doraise=True)
print("Bouton et fenetre de maintenance ajoutes.")