from pathlib import Path
import shutil, py_compile

p = Path("client/views/payroll_view.py")
shutil.copy2(p, str(p) + ".bak_debug_date_recrutement")
s = p.read_text(encoding="utf-8")

ancien = '        if fiche:\n            self.input_telephone_bulletin.setText('
nouveau = (
    '        print("[BULLETIN] matricule =", matricule)\n'
    '        print("[BULLETIN] fiches =", [\n'
    '            (f.get("matricule"), f.get("date_recrutement"))\n'
    '            for f in fiches\n'
    '        ])\n'
    '        print("[BULLETIN] fiche choisie =", fiche)\n'
    '        if fiche:\n'
    '            self.input_telephone_bulletin.setText('
)

if s.count(ancien) != 1:
    raise SystemExit("Bloc introuvable : " + str(s.count(ancien)))

s = s.replace(ancien, nouveau, 1)
p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("Journal ajoute.")