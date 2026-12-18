import os, sys, argparse, traceback
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QPA_FONTDIR", r"C:\Windows\Fonts")
if getattr(sys, "frozen", False):
    CLIENT = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
else:
    CLIENT = os.environ.get("ENOUMECO_CLIENT_DIR") or str(Path(__file__).resolve().parent.parent / "client")
    sys.path.insert(0, CLIENT)
os.chdir(CLIENT)

ap = argparse.ArgumentParser()
ap.add_argument("--base", default="http://127.0.0.1:8000")
ap.add_argument("--token")
ap.add_argument("--user")
ap.add_argument("--password")
ap.add_argument("--eleve", type=int, required=True)
ap.add_argument("--bimestre", required=True)
ap.add_argument("--out", required=True)
args = ap.parse_args()

from PySide6.QtWidgets import QApplication, QMessageBox
app = QApplication([])

msgs = []
def _fake(nom):
    def f(*a, **k):
        msgs.append(nom + ": " + " | ".join(str(x) for x in a[1:3]))
        return QMessageBox.StandardButton.No if nom == "question" else QMessageBox.StandardButton.Ok
    return staticmethod(f)
for n in ("warning", "information", "critical", "question"):
    setattr(QMessageBox, n, _fake(n))

from services.api_client import APIClient
from views.bulletin_view import BulletinView

def fin(code, texte=""):
    if texte:
        print(texte, file=sys.stderr)
    if msgs:
        print("MESSAGES:", msgs, file=sys.stderr)
    sys.exit(code)

try:
    api = APIClient(base_url=args.base)
    if args.token:
        api.token = args.token
    else:
        api.login(args.user, args.password)

    st = api.request("GET", "/api/students/%d" % args.eleve)
    if not isinstance(st, dict):
        fin(3, "Reponse eleve inattendue: %r" % (st,))

    view = BulletinView(
        api,
        eleve_id=st.get("id", args.eleve),
        eleve_nom=str(st.get("nom", "")),
        eleve_prenom=str(st.get("prenom", "")),
    )
    view.student_data = st
    view.load_data()
    view.combo_bimestre.setCurrentText(args.bimestre)
    view.charger_matieres_classe()
    chemin = view.exporter_pdf_vers(args.out)
    if not chemin:
        fin(2, "Export PDF echoue (generer_apercu a renvoye False ou erreur interne).")
    print("PDF:", chemin)
    fin(0)
except SystemExit:
    raise
except Exception:
    fin(1, traceback.format_exc())
