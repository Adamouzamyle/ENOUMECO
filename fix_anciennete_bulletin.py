from pathlib import Path
import re, shutil, py_compile

p = Path("client/views/payroll_view.py")
shutil.copy2(p, str(p) + ".bak_anciennete_bulletin")
s = p.read_text(encoding="utf-8")

s, n1 = re.subn(r"Emploi occup(?![éÉA-Za-z])", "Emploi occupé", s)
s, n2 = re.subn(r"Anciennet(?![éÉA-Za-z])", "Ancienneté", s)
s, n3 = re.subn(r"Indemnit(?![éÉA-Za-z])", "Indemnité", s)

if not n1 or not n2 or not n3:
    raise SystemExit(
        "Libelles incomplets : occup=" + str(n1)
        + ", anciennete=" + str(n2)
        + ", indemnite=" + str(n3)
    )

methode = '''    @staticmethod
    def _calculer_anciennete(date_recrutement):
        from datetime import datetime, date
        import calendar

        texte = str(date_recrutement or "").strip()
        if not texte:
            return ""
        debut = None
        for format_date in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                debut = datetime.strptime(texte, format_date).date()
                break
            except ValueError:
                continue
        if debut is None:
            return ""
        fin = date.today()
        if debut > fin:
            return ""
        annees = fin.year - debut.year
        mois = fin.month - debut.month
        jours = fin.day - debut.day
        if jours < 0:
            mois -= 1
            mois_precedent = fin.month - 1 or 12
            annee_precedente = fin.year if fin.month > 1 else fin.year - 1
            jours += calendar.monthrange(
                annee_precedente, mois_precedent
            )[1]
        if mois < 0:
            annees -= 1
            mois += 12
        morceaux = []
        if annees:
            morceaux.append(
                str(annees) + (" an" if annees == 1 else " ans")
            )
        if mois:
            morceaux.append(str(mois) + " mois")
        if jours:
            morceaux.append(
                str(jours) + (" jour" if jours == 1 else " jours")
            )
        if not morceaux:
            return "0 jour"
        if len(morceaux) == 1:
            return morceaux[0]
        if len(morceaux) == 2:
            return morceaux[0] + " et " + morceaux[1]
        return ", ".join(morceaux[:-1]) + " et " + morceaux[-1]

    def generer_bulletin(self):'''

if s.count("    def generer_bulletin(self):") != 1:
    raise SystemExit("Methode generer_bulletin introuvable.")
s = s.replace("    def generer_bulletin(self):", methode, 1)

ancien = (
    '        anciennete = self._echapper_html(self.input_anciennete.text().strip() '
    'or fiche.get("anciennete", ""))'
)
nouveau = (
    '        anciennete_calculee = self._calculer_anciennete(\n'
    '            fiche.get("date_recrutement")\n'
    '        )\n'
    '        anciennete = self._echapper_html(\n'
    '            anciennete_calculee\n'
    '            or self.input_anciennete.text().strip()\n'
    '            or fiche.get("anciennete", "")\n'
    '        )'
)
if s.count(ancien) != 1:
    raise SystemExit("Calcul anciennete introuvable : " + str(s.count(ancien)))
s = s.replace(ancien, nouveau, 1)

p.write_text(s, encoding="utf-8")
py_compile.compile(str(p), doraise=True)
print("Libelles corriges et anciennete calculee automatiquement.")