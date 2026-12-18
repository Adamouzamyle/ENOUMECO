from pathlib import Path
import shutil, py_compile

p = Path("client/views/payroll_view.py")
shutil.copy2(p, str(p) + ".bak_libelles_edition_salaire")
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

remplacer(
    'form.addRow("Prnom :", prenom)',
    'form.addRow("Prénom :", prenom)',
    "formulaire Prenom",
)

remplacer(
    'form.addRow("Indemnit (KMF) :", indemnite)',
    'form.addRow("Indemnité (KMF) :", indemnite)',
    "formulaire Indemnite",
)

if erreurs:
    print("ECHEC, aucun fichier ecrit :")
    for e in erreurs:
        print(" -", e)
    raise SystemExit(1)

p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("Libelles corriges dans la table et le formulaire d'Edition de Salaire.")