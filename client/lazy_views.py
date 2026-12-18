import re, shutil, py_compile

SRC = "main.py"
mods = {
    "DashboardView": "dashboard_view",
    "AvancementEcolageView": "avancement_ecolage_view",
    "PayrollView": "payroll_view",
    "BibliothequeView": "bibliotheque_view",
    "StudentListView": "student_list_view",
    "StudentFormView": "student_form_view",
    "PaymentFormView": "payment_form_view",
    "SettingsView": "settings_view",
    "EvaluationView": "evaluation_view",
    "RecouvrementView": "recouvrement_view",
    "BulletinView": "bulletin_view",
}

shutil.copy(SRC, "main.py.bak_lazy")
lines = open(SRC, encoding="utf-8").read().split("\n")

def use_pat(name):
    return re.compile(r"^(\s*)(?:[\w\.]+\s*=\s*)" + name + r"\(")

def is_import(l):
    return l.lstrip().startswith(("from ", "import "))

safe = {}
for name in mods:
    p = use_pat(name)
    left = [l for l in lines
            if re.search(r"\b" + name + r"\b", l)
            and not is_import(l) and "Optional[" not in l and not p.match(l)]
    safe[name] = not left
    if left:
        print("IGNORE", name, "usages non standard :", left)

out = []
for l in lines:
    for name, ok in safe.items():
        if not ok:
            continue
        m = use_pat(name).match(l)
        if m:
            out.append(m.group(1) + "from views." + mods[name] + " import " + name)
            break
    out.append(l)

drop = {"from views." + mods[n] + " import " + n for n, ok in safe.items() if ok}
final = [l for l in out if l not in drop]

open(SRC, "w", encoding="utf-8").write("\n".join(final))
try:
    py_compile.compile(SRC, doraise=True)
    print("OK : main.py modifie et compile")
except py_compile.PyCompileError as e:
    shutil.copy("main.py.bak_lazy", SRC)
    print("ERREUR, main.py restaure :", e)
