from pathlib import Path
import re, shutil, py_compile

client = Path("client/views/payroll_view.py")
serveur = Path("server/main.py")
shutil.copy2(client, str(client) + ".bak_date_recrutement")
shutil.copy2(serveur, str(serveur) + ".bak_date_recrutement")

s = client.read_text(encoding="utf-8")
t = serveur.read_text(encoding="utf-8")
erreurs = []

def remplacer(texte, ancien, nouveau, nom):
    n = texte.count(ancien)
    if n != 1:
        erreurs.append(nom + " (occurrences=" + str(n) + ")")
        return texte
    return texte.replace(ancien, nouveau, 1)

s = remplacer(
    s,
    'form.addRow("Date de paiement :", date_paiement)',
    'form.addRow("Date de recrutement :", date_paiement)',
    "libelle formulaire date recrutement",
)

s = remplacer(
    s,
    '            "date_paiement": date_paiement.date().toString("yyyy-MM-dd"),',
    '            "date_paiement": date_paiement.date().toString("yyyy-MM-dd"),\n'
    '            "date_recrutement": date_paiement.date().toString("yyyy-MM-dd"),',
    "envoi date recrutement",
)

s = remplacer(
    s,
    "        self.input_categorie = QLineEdit()",
    "        self.input_categorie = QLineEdit()\n"
    "        self.input_categorie.setReadOnly(True)",
    "lecture seule date recrutement",
)

s, n = re.subn(
    r'\("Cat[^"]*"\s*,\s*self\.input_categorie\)',
    '("Date de recrutement :", self.input_categorie)',
    s,
    count=1,
)
if n != 1:
    erreurs.append("libelle bulletin date recrutement (occurrences=" + str(n) + ")")

s = remplacer(
    s,
    "        self.input_telephone_bulletin.clear()\n"
    "        self.input_adresse_bulletin.clear()",
    "        self.input_telephone_bulletin.clear()\n"
    "        self.input_adresse_bulletin.clear()\n"
    "        self.input_categorie.clear()",
    "effacement date recrutement",
)

s = remplacer(
    s,
    '            self.input_adresse_bulletin.setText(\n'
    '                str(fiche.get("adresse") or "")\n'
    '            )',
    '            self.input_adresse_bulletin.setText(\n'
    '                str(fiche.get("adresse") or "")\n'
    '            )\n'
    '            self.input_categorie.setText(\n'
    '                str(fiche.get("date_recrutement") or "")\n'
    '            )',
    "affichage date recrutement bulletin",
)

s = remplacer(
    s,
    'categorie = self._echapper_html(self.input_categorie.text().strip() or fiche.get("categorie", ""))',
    'categorie = self._echapper_html(\n'
    '            self.input_categorie.text().strip()\n'
    '            or fiche.get("date_recrutement", "")\n'
    '        )',
    "valeur date recrutement bulletin",
)

s, n = re.subn(
    r'Cat[^:<]*\s*:\s*<b>\{categorie\}</b>',
    'Date de recrutement : <b>{categorie}</b>',
    s,
    count=1,
)
if n != 1:
    erreurs.append("apercu bulletin date recrutement (occurrences=" + str(n) + ")")

t = remplacer(
    t,
    "    date_paiement = Column(String)\n\n# Creer la table payroll_entries",
    "    date_paiement = Column(String)\n"
    "    date_recrutement = Column(String)\n\n"
    "# Creer la table payroll_entries",
    "colonne modele date recrutement",
)

ancienne_migration = (
    '    if "date_paiement" not in [\n'
    '        row[1] for row in _conn.execute(\n'
    '            _sa_text("PRAGMA table_info(payroll_entries)")\n'
    '        ).fetchall()\n'
    '    ]:\n'
    '        _conn.execute(_sa_text(\n'
    '            "ALTER TABLE payroll_entries "\n'
    '            "ADD COLUMN date_paiement VARCHAR"\n'
    '        ))\n'
)
nouvelle_migration = ancienne_migration + (
    '    if "date_recrutement" not in [\n'
    '        row[1] for row in _conn.execute(\n'
    '            _sa_text("PRAGMA table_info(payroll_entries)")\n'
    '        ).fetchall()\n'
    '    ]:\n'
    '        _conn.execute(_sa_text(\n'
    '            "ALTER TABLE payroll_entries "\n'
    '            "ADD COLUMN date_recrutement VARCHAR"\n'
    '        ))\n'
)
t = remplacer(t, ancienne_migration, nouvelle_migration, "migration date recrutement")

t = remplacer(
    t,
    '            "date_paiement": e.date_paiement,\n',
    '            "date_paiement": e.date_paiement,\n'
    '            "date_recrutement": e.date_recrutement,\n',
    "serialisation date recrutement",
)

t = remplacer(
    t,
    '    entry.nom = data.get("nom")\n',
    '    if data.get("date_recrutement"):\n'
    '        entry.date_recrutement = data.get("date_recrutement")\n'
    '    entry.nom = data.get("nom")\n',
    "enregistrement date recrutement",
)

if erreurs:
    print("ECHEC, aucun fichier ecrit :")
    for e in erreurs:
        print(" -", e)
    raise SystemExit(1)

client.write_text(s, encoding="utf-8")
serveur.write_text(t, encoding="utf-8")
py_compile.compile(str(client), doraise=True)
py_compile.compile(str(serveur), doraise=True)
print("Date de recrutement ajoutee au formulaire, a la base et au bulletin.")