from pathlib import Path
import shutil, py_compile

p = Path("client/views/payroll_view.py")
shutil.copy2(p, str(p) + ".bak_format_date_recrutement")
s = p.read_text(encoding="utf-8")
erreurs = []

def remplacer(ancien, nouveau, nom):
    global s
    n = s.count(ancien)
    if n != 1:
        erreurs.append(nom + " (occurrences=" + str(n) + ")")
        return
    s = s.replace(ancien, nouveau, 1)

journal = (
    '        print("[BULLETIN] matricule =", matricule)\n'
    '        print("[BULLETIN] fiches =", [\n'
    '            (f.get("matricule"), f.get("date_recrutement"))\n'
    '            for f in fiches\n'
    '        ])\n'
    '        print("[BULLETIN] fiche choisie =", fiche)\n'
)
remplacer(journal, "", "suppression journal")

remplacer(
    '            self.input_categorie.setText(\n'
    '                str(fiche.get("date_recrutement") or "")\n'
    '            )',
    '            date_recrutement = str(\n'
    '                fiche.get("date_recrutement") or ""\n'
    '            ).strip()\n'
    '            parties = date_recrutement.split("-")\n'
    '            if len(parties) == 3 and len(parties[0]) == 4:\n'
    '                date_recrutement = "-".join(reversed(parties))\n'
    '            self.input_categorie.setText(date_recrutement)',
    "format champ date recrutement",
)

remplacer(
    '        categorie = self._echapper_html(\n'
    '            self.input_categorie.text().strip()\n'
    '            or fiche.get("date_recrutement", "")\n'
    '        )',
    '        date_recrutement_fiche = str(\n'
    '            fiche.get("date_recrutement") or ""\n'
    '        ).strip()\n'
    '        parties = date_recrutement_fiche.split("-")\n'
    '        if len(parties) == 3 and len(parties[0]) == 4:\n'
    '            date_recrutement_fiche = "-".join(reversed(parties))\n'
    '        categorie = self._echapper_html(\n'
    '            self.input_categorie.text().strip()\n'
    '            or date_recrutement_fiche\n'
    '        )',
    "format bulletin date recrutement",
)

if erreurs:
    print("ECHEC, aucun fichier ecrit :")
    for e in erreurs:
        print(" -", e)
    raise SystemExit(1)

p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("Journal supprime et date formatee en JJ-MM-AAAA.")