# -*- coding: utf-8 -*-
from __future__ import annotations

import os
import shutil
import sqlite3
import subprocess
import tempfile
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel,
    QMessageBox, QPushButton, QTextEdit, QVBoxLayout,
    QProgressBar, QApplication,
)


class MaintenanceDialog(QDialog):
    """Sauvegarde, restauration et optimisation d'ENOUMECO."""

    def __init__(self, project_root, parent=None):
        super().__init__(parent)
        self.project_root = Path(project_root).resolve()
        self.server_dir = self.project_root / "server"
        self.db_path = self.server_dir / "enoumeco.db"
        self.setWindowTitle("Maintenance - ENOUMECO")
        self.resize(780, 560)
        self._construire_interface()

    def _construire_interface(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        titre = QLabel("🛠 Maintenance de l'application")
        titre.setStyleSheet(
            "font-size: 22px; font-weight: 700; color: #102a43;"
        )
        layout.addWidget(titre)

        sous_titre = QLabel(
            "Sauvegardez les données, restaurez une archive ou "
            "optimisez la base de données."
        )
        sous_titre.setWordWrap(True)
        sous_titre.setStyleSheet("color: #627d98; font-size: 12px;")
        layout.addWidget(sous_titre)

        cartes = QHBoxLayout()
        cartes.setSpacing(12)

        cartes.addWidget(self._carte(
            "💾 Sauvegarde",
            "Créer une archive RAR de la base et des documents.",
            "Créer une sauvegarde",
            self.sauvegarder,
        ))
        cartes.addWidget(self._carte(
            "♻️ Restauration",
            "Restaurer une sauvegarde RAR existante.",
            "Restaurer une sauvegarde",
            self.restaurer,
        ))
        cartes.addWidget(self._carte(
            "⚡ Optimisation",
            "Nettoyer les caches et compacter la base SQLite.",
            "Optimiser maintenant",
            self.optimiser,
        ))
        layout.addLayout(cartes)

        info = QLabel(
            "Base utilisée : " + str(self.db_path)
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #486581; font-size: 11px;")
        layout.addWidget(info)

        self.cadre_progression = QFrame()
        self.cadre_progression.setStyleSheet(
            "QFrame {background: #eff6ff; border: 1px solid #bfdbfe; "
            "border-radius: 8px;}"
        )
        progression_layout = QVBoxLayout(
            self.cadre_progression
        )
        progression_layout.setContentsMargins(12, 8, 12, 8)
        progression_layout.setSpacing(5)

        self.label_progression = QLabel(
            "Préparation..."
        )
        self.label_progression.setStyleSheet(
            "color: #1e3a8a; font-size: 11px; "
            "font-weight: 600;"
        )
        progression_layout.addWidget(
            self.label_progression
        )

        self.barre_progression = QProgressBar()
        self.barre_progression.setRange(0, 100)
        self.barre_progression.setValue(0)
        self.barre_progression.setFormat("%p %")
        self.barre_progression.setFixedHeight(16)
        progression_layout.addWidget(
            self.barre_progression
        )

        self.cadre_progression.hide()
        layout.addWidget(self.cadre_progression)

        self.journal = QTextEdit()
        self.journal.setReadOnly(True)
        self.journal.setPlaceholderText(
            "Les opérations effectuées apparaîtront ici."
        )
        self.journal.setStyleSheet(
            "QTextEdit {background: #0f172a; color: #dbeafe; "
            "border-radius: 8px; padding: 10px; font-family: Consolas;}"
        )
        layout.addWidget(self.journal, 1)

        bas = QHBoxLayout()
        bas.addStretch()
        fermer = QPushButton("Fermer")
        fermer.clicked.connect(self.accept)
        bas.addWidget(fermer)
        layout.addLayout(bas)

    def _carte(self, titre, description, bouton, action):
        carte = QFrame()
        carte.setStyleSheet(
            "QFrame {background: white; border: 1px solid #e6edf5; "
            "border-radius: 10px;}"
        )
        layout = QVBoxLayout(carte)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        label_titre = QLabel(titre)
        label_titre.setStyleSheet(
            "font-size: 15px; font-weight: 700; color: #102a43;"
        )
        layout.addWidget(label_titre)

        label_description = QLabel(description)
        label_description.setWordWrap(True)
        label_description.setStyleSheet(
            "color: #627d98; font-size: 11px;"
        )
        layout.addWidget(label_description)
        layout.addStretch()

        bouton_action = QPushButton(bouton)
        bouton_action.setCursor(Qt.PointingHandCursor)
        bouton_action.setStyleSheet(
            "QPushButton {background: #174ea6; color: white; "
            "border: none; border-radius: 7px; padding: 9px 12px; "
            "font-weight: 600;}"
            "QPushButton:hover {background: #0b3d91;}"
        )
        bouton_action.clicked.connect(action)
        layout.addWidget(bouton_action)
        return carte

    def _journaliser(self, message):
        self.journal.append(message)

    def _progression(self, valeur, texte):
        self.cadre_progression.show()
        self.barre_progression.setValue(valeur)
        self.label_progression.setText(
            texte + " — " + str(valeur) + " %"
        )
        QApplication.processEvents()

    def _fin_progression(self, texte="Terminé"):
        self._progression(100, texte)
        QApplication.processEvents()

    def _trouver_rar(self):
        candidats = [
            shutil.which("rar"),
            shutil.which("winrar"),
            r"C:\Program Files\WinRAR\Rar.exe",
            r"C:\Program Files (x86)\WinRAR\Rar.exe",
        ]
        for candidat in candidats:
            if candidat and Path(candidat).exists():
                return str(candidat)
        return None

    @staticmethod
    def _copier_base(source, destination):
        src = sqlite3.connect(str(source))
        dst = sqlite3.connect(str(destination))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()

    def sauvegarder(self):
        if not self.db_path.exists():
            QMessageBox.warning(
                self, "Sauvegarde",
                "La base de données est introuvable :\n" + str(self.db_path),
            )
            return
        rar = self._trouver_rar()
        if not rar:
            QMessageBox.warning(
                self, "Sauvegarde",
                "WinRAR est requis pour créer une archive .rar.\n\n"
                "Installez WinRAR ou ajoutez Rar.exe au PATH.",
            )
            return

        horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
        chemin, _ = QFileDialog.getSaveFileName(
            self, "Enregistrer la sauvegarde",
            "enoumeco_sauvegarde_" + horodatage + ".rar",
            "Archive RAR (*.rar)",
        )
        if not chemin:
            return
        if not chemin.lower().endswith(".rar"):
            chemin += ".rar"

        self._progression(0, "Préparation de la sauvegarde")
        try:
            with tempfile.TemporaryDirectory() as temporaire:
                staging = Path(temporaire) / "sauvegarde"
                staging.mkdir(parents=True)
                self._progression(20, "Copie de la base")
                self._copier_base(
                    self.db_path, staging / "enoumeco.db"
                )
                self._progression(40, "Base copiée")

                for nom in ("uploads", "documents", "files"):
                    source = self.server_dir / nom
                    if source.exists() and source.is_dir():
                        shutil.copytree(source, staging / nom)

                self._progression(55, "Copie des documents")
                (staging / "manifeste.txt").write_text(
                    "ENOUMECO\nDate : " + datetime.now().isoformat()
                    + "\nBase : enoumeco.db\n",
                    encoding="utf-8",
                )

                self._progression(75, "Création de l'archive RAR")
                resultat = subprocess.run(
                    [rar, "a", "-r", "-idq", str(Path(chemin).resolve()), "."],
                    cwd=str(staging),
                    capture_output=True,
                    text=True,
                )
                if resultat.returncode not in (0, 1):
                    raise RuntimeError(
                        resultat.stderr or resultat.stdout
                        or "Échec de la création de l'archive."
                    )
            self._fin_progression("Sauvegarde terminée")
            self._journaliser(
                "Sauvegarde créée : " + chemin
            )
            QMessageBox.information(
                self, "Sauvegarde",
                "Sauvegarde terminée :\n" + chemin,
            )
        except Exception as erreur:
            self._journaliser("ERREUR sauvegarde : " + str(erreur))
            QMessageBox.critical(self, "Sauvegarde", str(erreur))

    def restaurer(self):
        rar = self._trouver_rar()
        if not rar:
            QMessageBox.warning(
                self, "Restauration",
                "WinRAR est requis pour extraire une archive .rar.",
            )
            return
        chemin, _ = QFileDialog.getOpenFileName(
            self, "Choisir une sauvegarde", "",
            "Archive RAR (*.rar)",
        )
        if not chemin:
            return

        reponse = QMessageBox.warning(
            self, "Restauration",
            "La base actuelle sera remplacée par celle de la sauvegarde.\n\n"
            "Une copie de sécurité sera créée automatiquement.\n"
            "Fermez le serveur avant de continuer.\n\nContinuer ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return

        self._progression(0, "Préparation de la restauration")
        try:
            with tempfile.TemporaryDirectory() as temporaire:
                extraction = Path(temporaire)
                self._progression(10, "Extraction de l'archive")
                resultat = subprocess.run(
                    [rar, "x", "-o+", "-idq", chemin, str(extraction)],
                    capture_output=True,
                    text=True,
                )
                if resultat.returncode not in (0, 1):
                    raise RuntimeError(
                        resultat.stderr or resultat.stdout
                        or "Échec de l'extraction."
                    )

                self._progression(45, "Recherche de la base")
                base_source = next(
                    extraction.rglob("enoumeco.db"), None
                )
                if base_source is None:
                    raise RuntimeError(
                        "Aucune base enoumeco.db trouvée dans l'archive."
                    )

                archives = self.server_dir / "_archives"
                archives.mkdir(exist_ok=True)
                securite = archives / (
                    "avant_restauration_"
                    + datetime.now().strftime("%Y%m%d_%H%M%S")
                    + ".db"
                )
                if self.db_path.exists():
                    self._copier_base(self.db_path, securite)

                self._progression(75, "Restauration de la base")
                self._copier_base(base_source, self.db_path)
                self._progression(90, "Restauration terminée")

                for nom in ("uploads", "documents", "files"):
                    source = extraction / nom
                    if source.exists() and source.is_dir():
                        destination = self.server_dir / nom
                        if destination.exists():
                            shutil.rmtree(destination)
                        shutil.copytree(source, destination)

            self._fin_progression("Restauration terminée")
            self._journaliser("Restauration effectuée depuis : " + chemin)
            QMessageBox.information(
                self, "Restauration",
                "Restauration terminée.\n\n"
                "Redémarrez le serveur et le client.\n"
                "Copie de sécurité : " + str(securite),
            )
        except Exception as erreur:
            self._journaliser("ERREUR restauration : " + str(erreur))
            QMessageBox.critical(self, "Restauration", str(erreur))

    @staticmethod
    def _taille_lisible(octets):
        for unite in ("o", "Ko", "Mo", "Go"):
            if octets < 1024:
                return f"{octets:.1f} {unite}"
            octets /= 1024
        return f"{octets:.1f} To"

    def optimiser(self):
        reponse = QMessageBox.question(
            self, "Optimisation",
            "Nettoyer les caches et compacter la base de données ?",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reponse != QMessageBox.Yes:
            return

        libere = 0
        avant = self.db_path.stat().st_size if self.db_path.exists() else 0

        for nom in ("temp", "tmp", "cache"):
            dossier = self.project_root / nom
            if dossier.exists() and dossier.is_dir():
                for racine, dossiers, fichiers in os.walk(dossier):
                    for fichier in fichiers:
                        try:
                            libere += (Path(racine) / fichier).stat().st_size
                        except OSError:
                            pass
                shutil.rmtree(dossier, ignore_errors=True)
                self._journaliser("Dossier supprimé : " + str(dossier))

        exclusions = {"venv", ".venv", ".git", "build", "dist"}
        for racine, dossiers, fichiers in os.walk(self.project_root):
            dossiers[:] = [d for d in dossiers if d not in exclusions]
            for nom in list(dossiers):
                if nom == "__pycache__":
                    chemin = Path(racine) / nom
                    for f in chemin.rglob("*"):
                        if f.is_file():
                            try:
                                libere += f.stat().st_size
                            except OSError:
                                pass
                    shutil.rmtree(chemin, ignore_errors=True)
                    dossiers.remove(nom)
            for nom in fichiers:
                if nom.endswith((".pyc", ".tmp")) or nom == "Thumbs.db":
                    fichier = Path(racine) / nom
                    try:
                        libere += fichier.stat().st_size
                        fichier.unlink()
                    except OSError:
                        pass

        base_optimisee = False
        if self.db_path.exists():
            try:
                connexion = sqlite3.connect(str(self.db_path))
                connexion.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                connexion.execute("PRAGMA optimize")
                connexion.execute("VACUUM")
                connexion.close()
                base_optimisee = True
            except Exception as erreur:
                self._journaliser("ERREUR SQLite : " + str(erreur))

        apres = self.db_path.stat().st_size if self.db_path.exists() else 0
        gain_base = max(avant - apres, 0)
        total = libere + gain_base
        self._journaliser(
            "Optimisation : " + self._taille_lisible(total) + " libérés."
        )

        QMessageBox.information(
            self, "Optimisation",
            "Nettoyage terminé.\n\n"
            "Espace libéré : " + self._taille_lisible(total) + "\n"
            "Base compactée : " + ("oui" if base_optimisee else "non"),
        )