# -*- coding: utf-8 -*-
from typing import Any, Dict, List, Optional
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)



MATIERES_CONFIG = {
    "FRANCAIS": ["CB1 (Exp.O)", "CB2 (Exp.Ec)", "CB3 (Lect.)", "Ecriture", "Dictée", "Récit/Chant"],
    "MATHS": ["CB1 (Arith)", "CB2 (SMG)", "Résol.Probl"],
    "EVEIL": ["CB1 (Scien)", "CB2 (H-G.E)", "ACT.CONC.", "E.P.S."],
    "LANGUES": ["Anglais", "Arabe"],
}



# Bimestres utilisés dans toute l'application
BIMESTRES = [
    "Bimestre 1",
    "Bimestre 2",
    "Bimestre 3",
    "Bimestre 4",
    "Bimestre 5",
]

# Alias pour compatibilité avec les anciens imports
PALIERS = BIMESTRES



class DescriptionInputWidget(QWidget):
    """Ligne de saisie à trois colonnes, avec 0 par défaut."""


    COLUMN_WIDTH = 155
    LABEL_WIDTH = 290
    SPIN_WIDTH = 70


    def __init__(self, matiere, description, parent=None):
        super().__init__(parent)
        self.matiere = matiere
        self.description = description
        self.init_ui()


    def _spin_range(self, minimum, maximum):
        box = QDoubleSpinBox()
        # Plage normale (minimum à maximum)
        box.setRange(minimum, maximum)
        box.setDecimals(1)
        box.setSingleStep(0.1)
        box.setFixedWidth(self.SPIN_WIDTH)
        box.setAlignment(Qt.AlignCenter)
        box.setKeyboardTracking(False)
        # Valeur 0 comme valeur spéciale (affichée même si hors plage)
        box.setSpecialValueText("0")
        box.setValue(minimum)
        return box


    def init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(0)
        layout.setVerticalSpacing(4)


        lbl_desc = QLabel(self.description)
        lbl_desc.setFixedWidth(self.LABEL_WIDTH)
        lbl_desc.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        lbl_desc.setStyleSheet("font-weight: bold; color: #2c3e50; padding-right: 10px;")
        layout.addWidget(lbl_desc, 0, 0)


        # 1ère colonne : min 8, max 10
        self.competence_10 = self._spin_range(8.0, 10.0)
        # 2ème colonne : min 6, max 7
        self.competence_7 = self._spin_range(6.0, 7.0)
        # 3ème colonne : min 0, max 5
        self.competence_5 = self._spin_range(0.0, 5.0)
        
        self._boxes = [self.competence_10, self.competence_7, self.competence_5]


        for col, widget in enumerate(self._boxes, start=1):
            wrapper = QWidget()
            wrapper.setFixedWidth(self.COLUMN_WIDTH)
            wrapper_layout = QHBoxLayout(wrapper)
            wrapper_layout.setContentsMargins(0, 0, 0, 0)
            wrapper_layout.setAlignment(Qt.AlignCenter)
            wrapper_layout.addWidget(widget)
            layout.addWidget(wrapper, 0, col)


        layout.setColumnMinimumWidth(0, self.LABEL_WIDTH)
        for col in range(1, 4):
            layout.setColumnMinimumWidth(col, self.COLUMN_WIDTH)


    def get_data(self):
        values = []
        for box in self._boxes:
            value = box.value()
            # Si valeur = minimum de la plage → None (case non modifiée)
            if value == box.minimum():
                values.append(None)
            else:
                values.append(float(value))
        return {
            "matiere": self.matiere,
            "description": self.description,
            "competence_10": values[0],
            "competence_7": values[1],
            "competence_5": values[2],
            "maitrise_8": None,
            "maitrise_6": None,
            "maitrise_0": None,
        }


    def set_data(self, data):
        """Ne fait rien - on garde minimum par défaut."""
        pass



class MatiereGroup(QWidget):
    """Bloc matière utilisant une grille unique pour titres et saisies."""


    COLUMN_WIDTH = 155
    LABEL_WIDTH = 290


    def __init__(self, matiere, descriptions, parent=None):
        super().__init__(parent)
        self.matiere = matiere
        self.descriptions = descriptions
        self.widgets = []
        self.init_ui()


    @staticmethod
    def _header_label(text, color):
        lbl = QLabel(text)
        lbl.setFixedSize(70, 27)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(
            f"font-weight: bold; color: white; background-color: {color}; "
            "padding: 4px; border-radius: 4px;"
        )
        return lbl


    def _header_pair(self, top_text, top_color, bottom_text, bottom_color):
        cell = QWidget()
        cell.setFixedWidth(self.COLUMN_WIDTH)
        cell.setFixedHeight(64)
        cell_layout = QVBoxLayout(cell)
        cell_layout.setContentsMargins(0, 0, 0, 0)
        cell_layout.setSpacing(4)
        cell_layout.setAlignment(Qt.AlignCenter)
        cell_layout.addWidget(self._header_label(top_text, top_color))
        cell_layout.addWidget(self._header_label(bottom_text, bottom_color))
        return cell


    def init_ui(self):
        layout = QGridLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setHorizontalSpacing(0)
        layout.setVerticalSpacing(5)
        layout.setColumnMinimumWidth(0, self.LABEL_WIDTH)
        for col in range(1, 4):
            layout.setColumnMinimumWidth(col, self.COLUMN_WIDTH)


        title = QLabel(f"📖 {self.matiere}")
        title.setFixedWidth(self.LABEL_WIDTH)
        title.setFixedHeight(64)
        title.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        title.setStyleSheet(
            "color: #2980b9; background-color: #EBF5FB; "
            "font-weight: bold; font-size: 13px; padding-left: 14px;"
        )
        layout.addWidget(title, 0, 0)


        pairs = [
            ("/10", "#3498db", "/8", "#27ae60"),
            ("/7", "#2980b9", "/6", "#1e8449"),
            ("/5", "#1f618d", "/0", "#145a32"),
        ]
        for col, pair in enumerate(pairs, start=1):
            layout.addWidget(self._header_pair(*pair), 0, col)


        for row, desc in enumerate(self.descriptions, start=1):
            input_row = DescriptionInputWidget(self.matiere, desc)
            self.widgets.append(input_row)
            desc_label = input_row.findChild(QLabel)
            layout.addWidget(desc_label, row, 0)
            for col, box in enumerate(input_row._boxes, start=1):
                wrapper = QWidget()
                wrapper.setFixedWidth(self.COLUMN_WIDTH)
                wrapper_layout = QHBoxLayout(wrapper)
                wrapper_layout.setContentsMargins(0, 0, 0, 0)
                wrapper_layout.setAlignment(Qt.AlignCenter)
                wrapper_layout.addWidget(box)
                layout.addWidget(wrapper, row, col)


    def get_all_data(self):
        return [w.get_data() for w in self.widgets]



class BimestreSection(QGroupBox):
    """Section d'un bimestre : compétences et niveaux de maîtrise."""


    def __init__(self, bimestre_nom, parent=None):
        super().__init__(bimestre_nom, parent)
        self.bimestre_nom = bimestre_nom
        self.matiere_groups = []
        self.init_ui()


    @staticmethod
    def _group_title(text, color):
        lbl = QLabel(text)
        lbl.setFixedSize(220, 28)
        lbl.setAlignment(Qt.AlignCenter)
        lbl.setStyleSheet(
            f"font-weight: bold; font-size: 11px; color: white; "
            f"background-color: {color}; padding: 5px; border-radius: 4px;"
        )
        return lbl


    def init_ui(self):
        layout = QGridLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        layout.setHorizontalSpacing(0)
        layout.setVerticalSpacing(5)


        label_w = MatiereGroup.LABEL_WIDTH
        col_w = MatiereGroup.COLUMN_WIDTH


        layout.setColumnMinimumWidth(0, label_w)
        for col in range(1, 4):
            layout.setColumnMinimumWidth(col, col_w)


        blank = QWidget()
        blank.setFixedWidth(label_w)
        layout.addWidget(blank, 0, 0)


        comp_cell = QWidget()
        comp_cell.setFixedWidth(col_w)
        comp_layout = QHBoxLayout(comp_cell)
        comp_layout.setContentsMargins(0, 0, 0, 0)
        comp_layout.setAlignment(Qt.AlignCenter)
        comp_layout.addWidget(self._group_title("COMPÉTENCES", "#2980b9"))
        layout.addWidget(comp_cell, 0, 1)


        amp = QLabel("&")
        amp.setFixedWidth(col_w)
        amp.setAlignment(Qt.AlignCenter)
        amp.setStyleSheet(
            "font-size: 30px; font-weight: bold; color: #000000;"
        )
        layout.addWidget(amp, 0, 2)


        mait_cell = QWidget()
        mait_cell.setFixedWidth(col_w)
        mait_layout = QHBoxLayout(mait_cell)
        mait_layout.setContentsMargins(0, 0, 0, 0)
        mait_layout.setAlignment(Qt.AlignCenter)
        mait_layout.addWidget(self._group_title("NIVEAU MAÎTRISE", "#1e8449"))
        layout.addWidget(mait_cell, 0, 3)


        spacer = QWidget()
        spacer.setFixedHeight(8)
        layout.addWidget(spacer, 1, 0, 1, 4)


        row = 2
        for matiere, descriptions in MATIERES_CONFIG.items():
            group = MatiereGroup(matiere, descriptions)
            self.matiere_groups.append(group)
            layout.addWidget(group, row, 0, 1, 4)
            row += 1


        self.setLayout(layout)


    def get_all_data(self):
        all_data = []
        for group in self.matiere_groups:
            all_data.extend(group.get_all_data())
        return all_data



# Alias pour compatibilité avec bulletin_view.py
PalierSection = BimestreSection



class BulletinSettingsView(QWidget):
    back_clicked = Signal()
    save_requested = Signal(list)
    
    def __init__(self, api_client, periode: str = "Bimestre 1", parent=None):
        super().__init__(parent)
        self.api_client = api_client
        self.periode = periode
        self.settings_data = {}
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(0)
        layout.setContentsMargins(0, 0, 0, 0)
        
        header = QHBoxLayout()
        header.setContentsMargins(20, 15, 20, 15)
        self.btn_back = QPushButton("⬅️ Retour")
        self.btn_back.clicked.connect(self.back_clicked.emit)
        self.btn_back.setStyleSheet("font-weight: bold; padding: 8px 16px;")
        header.addWidget(self.btn_back)
        header.addStretch()
        title = QLabel(f"📊 Paramétrage des Bulletins - {self.periode}")
        title.setFont(QFont("Arial", 18, QFont.Bold))
        title.setStyleSheet("color: #2c3e50;")
        header.addWidget(title)
        header.addStretch()
        btn_max = QPushButton("⛶ Agrandir")
        btn_max.clicked.connect(self.toggle_maximize)
        btn_max.setStyleSheet("font-weight: bold; padding: 8px 16px;")
        header.addWidget(btn_max)
        layout.addLayout(header)
        
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setFixedHeight(2)
        layout.addWidget(sep)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        
        container = QWidget()
        container_layout = QVBoxLayout(container)
        container_layout.setSpacing(20)
        container_layout.setContentsMargins(20, 20, 20, 20)
        
        self.palier_sections = []
        
        if self.periode == "Bilan Annuel":
            for bimestre_nom in BIMESTRES:
                section = BimestreSection(bimestre_nom)
                self.palier_sections.append(section)
                container_layout.addWidget(section)
        else:
            if self.periode in BIMESTRES:
                section = BimestreSection(self.periode)
                self.palier_sections.append(section)
                container_layout.addWidget(section)
        
        buttons = QHBoxLayout()
        buttons.addStretch()
        btn_cancel = QPushButton("❌ Annuler")
        btn_cancel.setStyleSheet("background-color: #95a5a6; color: white; font-weight: bold; padding: 10px 20px; border-radius: 6px;")
        btn_cancel.clicked.connect(self.back_clicked.emit)
        btn_save = QPushButton("💾 Enregistrer tout")
        btn_save.setStyleSheet("background-color: #27ae60; color: white; font-weight: bold; padding: 10px 20px; border-radius: 6px;")
        btn_save.clicked.connect(self.on_save)
        buttons.addWidget(btn_cancel)
        buttons.addWidget(btn_save)
        container_layout.addLayout(buttons)
        
        scroll.setWidget(container)
        layout.addWidget(scroll)
    
    def toggle_maximize(self):
        if self.window().isMaximized():
            self.window().showNormal()
        else:
            self.window().showMaximized()
    
    def on_save(self):
        all_settings = []
        for section in self.palier_sections:
            all_settings.extend(section.get_all_data())
        try:
            for setting in all_settings:
                self.api_client.request("POST", "/api/bulletin-settings", json=setting, authenticated=True)
            QMessageBox.information(self, "Succès", f"{len(all_settings)} paramétrages enregistrés !")
            self.save_requested.emit(all_settings)
        except Exception as e:
            QMessageBox.critical(self, "Erreur", f"Erreur : {e}")


