from pathlib import Path
import re, shutil, py_compile

p = Path("client/views/payroll_view.py")
shutil.copy2(p, str(p) + ".bak_libelles_edition_salaire2")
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
    '"Matricule", "Nom", "Prnom", "N° de compte"',
    '"Matricule", "Nom", "Prénom", "N° de compte"',
    "colonne Prenom",
)

remplacer(
    '"Indemnit", "Prime", "Salaire Brut"',
    '"Indemnité", "Prime", "Salaire Brut"',
    "colonne Indemnite",
)

s, n_prenom = re.subn(
    r'form\.addRow\("Prnom([^"]*)"',
    lambda m: 'form.addRow("Prénom' + m.group(1) + '"',
    s,
    count=1,
)
if n_prenom != 1:
    erreurs.append("formulaire Prenom (occurrences=" + str(n_prenom) + ")")

s, n_indemnite = re.subn(
    r'form\.addRow\("Indemnit([^"]*)"',
    lambda m: 'form.addRow("Indemnité' + m.group(1) + '"',
    s,
    count=1,
)
if n_indemnite != 1:
    erreurs.append("formulaire Indemnite (occurrences=" + str(n_indemnite) + ")")

if erreurs:
    print("ECHEC, aucun fichier ecrit :")
    for e in erreurs:
        print(" -", e)
    raise SystemExit(1)

p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("Libelles corriges dans la table et le formulaire d'Edition de Salaire.")