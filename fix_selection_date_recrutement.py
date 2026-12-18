from pathlib import Path
import shutil, py_compile

p = Path("client/views/payroll_view.py")
shutil.copy2(p, str(p) + ".bak_selection_date_recrutement")
s = p.read_text(encoding="utf-8")
erreurs = []

def remplacer(ancien, nouveau, nom):
    global s
    n = s.count(ancien)
    if n != 1:
        erreurs.append(nom + " (occurrences=" + str(n) + ")")
        return
    s = s.replace(ancien, nouveau, 1)

ancien_coordonnees = (
    "        fiche = next(\n"
    '            (f for f in fiches if str(f.get("matricule", "")) == str(matricule)),\n'
    "            None,\n"
    "        )\n"
)
nouveau_coordonnees = (
    "        candidates = [\n"
    "            f for f in fiches\n"
    '            if str(f.get("matricule", "")) == str(matricule)\n'
    "        ]\n"
    "        fiche = max(\n"
    "            candidates,\n"
    "            key=lambda f: (\n"
    '                1 if str(f.get("date_recrutement") or "").strip() else 0,\n'
    '                int(f.get("id") or 0),\n'
    "            ),\n"
    "            default=None,\n"
    "        )\n"
)
remplacer(
    ancien_coordonnees,
    nouveau_coordonnees,
    "selection fiche coordonnees",
)

ancien_bulletin = (
    "            fiche = next(\n"
    '                (f for f in fiches if str(f.get("matricule", "")) == str(matricule)), {}\n'
    "            )\n"
)
nouveau_bulletin = (
    "            candidates = [\n"
    "                f for f in fiches\n"
    '                if str(f.get("matricule", "")) == str(matricule)\n'
    "            ]\n"
    "            fiche = max(\n"
    "                candidates,\n"
    "                key=lambda f: (\n"
    '                    1 if str(f.get("date_recrutement") or "").strip() else 0,\n'
    '                    int(f.get("id") or 0),\n'
    "                ),\n"
    "                default={},\n"
    "            )\n"
)
remplacer(
    ancien_bulletin,
    nouveau_bulletin,
    "selection fiche bulletin",
)

if erreurs:
    print("ECHEC, aucun fichier ecrit :")
    for e in erreurs:
        print(" -", e)
    raise SystemExit(1)

p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("Selection de la fiche corrigee.")