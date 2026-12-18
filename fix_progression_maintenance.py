from pathlib import Path
import shutil, py_compile

p = Path("client/views/maintenance_view.py")
shutil.copy2(p, str(p) + ".bak_progression")
s = p.read_text(encoding="utf-8")
erreurs = []

def remplacer(ancien, nouveau, nom):
    global s
    n = s.count(ancien)
    if n != 1:
        erreurs.append(nom + " (occurrences=" + str(n) + ")")
        return
    s = s.replace(ancien, nouveau, 1)

remplacer(
    "    QMessageBox, QPushButton, QTextEdit, QVBoxLayout,\n)",
    "    QMessageBox, QPushButton, QTextEdit, QVBoxLayout,\n"
    "    QProgressBar, QApplication,\n)",
    "imports progression",
)

remplacer(
    "        layout.addWidget(info)\n\n"
    "        self.journal = QTextEdit()",
    "        layout.addWidget(info)\n\n"
    "        self.cadre_progression = QFrame()\n"
    "        self.cadre_progression.setStyleSheet(\n"
    "            \"QFrame {background: #eff6ff; border: 1px solid #bfdbfe; \"\n"
    "            \"border-radius: 8px;}\"\n"
    "        )\n"
    "        progression_layout = QVBoxLayout(\n"
    "            self.cadre_progression\n"
    "        )\n"
    "        progression_layout.setContentsMargins(12, 8, 12, 8)\n"
    "        progression_layout.setSpacing(5)\n\n"
    "        self.label_progression = QLabel(\n"
    "            \"Préparation...\"\n"
    "        )\n"
    "        self.label_progression.setStyleSheet(\n"
    "            \"color: #1e3a8a; font-size: 11px; \"\n"
    "            \"font-weight: 600;\"\n"
    "        )\n"
    "        progression_layout.addWidget(\n"
    "            self.label_progression\n"
    "        )\n\n"
    "        self.barre_progression = QProgressBar()\n"
    "        self.barre_progression.setRange(0, 100)\n"
    "        self.barre_progression.setValue(0)\n"
    "        self.barre_progression.setFormat(\"%p %\")\n"
    "        self.barre_progression.setFixedHeight(16)\n"
    "        progression_layout.addWidget(\n"
    "            self.barre_progression\n"
    "        )\n\n"
    "        self.cadre_progression.hide()\n"
    "        layout.addWidget(self.cadre_progression)\n\n"
    "        self.journal = QTextEdit()",
    "cadre progression",
)

remplacer(
    "    def _journaliser(self, message):\n"
    "        self.journal.append(message)\n",
    "    def _journaliser(self, message):\n"
    "        self.journal.append(message)\n\n"
    "    def _progression(self, valeur, texte):\n"
    "        self.cadre_progression.show()\n"
    "        self.barre_progression.setValue(valeur)\n"
    "        self.label_progression.setText(\n"
    "            texte + \" — \" + str(valeur) + \" %\"\n"
    "        )\n"
    "        QApplication.processEvents()\n\n"
    "    def _fin_progression(self, texte=\"Terminé\"):\n"
    "        self._progression(100, texte)\n"
    "        QApplication.processEvents()\n",
    "methodes progression",
)

remplacer(
    "        self.cadre_progression = QFrame()",
    "",
    "neutralisation",
) if False else None

remplacer(
    "        try:\n"
    "            with tempfile.TemporaryDirectory() as temporaire:\n"
    "                staging = Path(temporaire) / \"sauvegarde\"",
    "        self._progression(0, \"Préparation de la sauvegarde\")\n"
    "        try:\n"
    "            with tempfile.TemporaryDirectory() as temporaire:\n"
    "                staging = Path(temporaire) / \"sauvegarde\"",
    "progression debut sauvegarde",
)

remplacer(
    "                self._copier_base(self.db_path, staging / \"enoumeco.db\")\n",
    "                self._progression(20, \"Copie de la base\")\n"
    "                self._copier_base(\n"
    "                    self.db_path, staging / \"enoumeco.db\"\n"
    "                )\n"
    "                self._progression(40, \"Base copiée\")\n",
    "progression copie base",
)

remplacer(
    "                (staging / \"manifeste.txt\").write_text(",
    "                self._progression(55, \"Copie des documents\")\n"
    "                (staging / \"manifeste.txt\").write_text(",
    "progression documents",
)

remplacer(
    "                resultat = subprocess.run(\n"
    "                    [rar, \"a\", \"-r\", \"-idq\", str(Path(chemin).resolve()), \".\"],",
    "                self._progression(75, \"Création de l'archive RAR\")\n"
    "                resultat = subprocess.run(\n"
    "                    [rar, \"a\", \"-r\", \"-idq\", str(Path(chemin).resolve()), \".\"],",
    "progression archive",
)

remplacer(
    "            self._journaliser(\n"
    "                \"Sauvegarde créée : \" + chemin\n"
    "            )",
    "            self._fin_progression(\"Sauvegarde terminée\")\n"
    "            self._journaliser(\n"
    "                \"Sauvegarde créée : \" + chemin\n"
    "            )",
    "progression fin sauvegarde",
)

remplacer(
    "        try:\n"
    "            with tempfile.TemporaryDirectory() as temporaire:\n"
    "                extraction = Path(temporaire)",
    "        self._progression(0, \"Préparation de la restauration\")\n"
    "        try:\n"
    "            with tempfile.TemporaryDirectory() as temporaire:\n"
    "                extraction = Path(temporaire)",
    "progression debut restauration",
)

remplacer(
    "                resultat = subprocess.run(\n"
    "                    [rar, \"x\", \"-o+\", \"-idq\", chemin, str(extraction)],",
    "                self._progression(10, \"Extraction de l'archive\")\n"
    "                resultat = subprocess.run(\n"
    "                    [rar, \"x\", \"-o+\", \"-idq\", chemin, str(extraction)],",
    "progression extraction",
)

remplacer(
    "                base_source = next(\n"
    "                    extraction.rglob(\"enoumeco.db\"), None\n"
    "                )",
    "                self._progression(45, \"Recherche de la base\")\n"
    "                base_source = next(\n"
    "                    extraction.rglob(\"enoumeco.db\"), None\n"
    "                )",
    "progression recherche base",
)

remplacer(
    "                self._copier_base(base_source, self.db_path)",
    "                self._progression(75, \"Restauration de la base\")\n"
    "                self._copier_base(base_source, self.db_path)\n"
    "                self._progression(90, \"Restauration terminée\")",
    "progression copie restauration",
)

remplacer(
    "            self._journaliser(\"Restauration effectuée depuis : \" + chemin)",
    "            self._fin_progression(\"Restauration terminée\")\n"
    "            self._journaliser(\"Restauration effectuée depuis : \" + chemin)",
    "progression fin restauration",
)

if erreurs:
    print("ECHEC, aucun fichier ecrit :")
    for e in erreurs:
        print(" -", e)
    raise SystemExit(1)

p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("Progression ajoutee a la sauvegarde et a la restauration.")