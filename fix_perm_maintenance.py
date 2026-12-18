from pathlib import Path
import shutil, py_compile

erreurs = []

# 1) Catalogue des permissions
p1 = Path("client/views/settings_view.py")
shutil.copy2(p1, str(p1) + ".bak_perm_maintenance")
s1 = p1.read_text(encoding="utf-8")

ancien1 = '            "Produit",\n            "Produits Enoumeco",\n            "Paramètre des Utilisateurs",'
nouveau1 = '            "Produit",\n            "Produits Enoumeco",\n            "Paramètre des Utilisateurs",\n            "Maintenance",'
if s1.count(ancien1) != 1:
    erreurs.append("catalogue Administration: " + str(s1.count(ancien1)))
else:
    s1 = s1.replace(ancien1, nouveau1, 1)
    p1.write_text(s1, encoding="utf-8")
    py_compile.compile(str(p1), doraise=True)

# 2) Contrôle d'accès du bouton Maintenance
p2 = Path("client/views/dashboard_view.py")
shutil.copy2(p2, str(p2) + ".bak_perm_maintenance")
s2 = p2.read_text(encoding="utf-8")

ancien2 = '''    def _module_autorise(self, module: str) -> bool:
        permissions = self.permissions or {}
        if permissions.get("acces_complet"):
            return True
        return module in (permissions.get("modules") or [])
'''
nouveau2 = ancien2 + '''
    def _onglet_autorise(self, module: str, onglet: str) -> bool:
        permissions = self.permissions or {}
        if permissions.get("acces_complet"):
            return True
        onglets = permissions.get("onglets") or {}
        return onglet in (onglets.get(module) or [])
'''
if s2.count(ancien2) != 1:
    erreurs.append("helper _onglet_autorise: " + str(s2.count(ancien2)))
else:
    s2 = s2.replace(ancien2, nouveau2, 1)

ancien3 = '''        maintenance_button.clicked.connect(
            self.maintenance_clicked.emit
        )
        layout.addWidget(maintenance_button)
'''
nouveau3 = '''        maintenance_button.clicked.connect(
            self.maintenance_clicked.emit
        )
        if self._onglet_autorise("Administration", "Maintenance"):
            layout.addWidget(maintenance_button)
'''
if s2.count(ancien3) != 1:
    erreurs.append("ajout conditionnel bouton: " + str(s2.count(ancien3)))
else:
    s2 = s2.replace(ancien3, nouveau3, 1)

if erreurs:
    print("ECHEC, fichiers non modifies :")
    for e in erreurs:
        print(" -", e)
    raise SystemExit(1)

p2.write_text(s2, encoding="utf-8")
py_compile.compile(str(p2), doraise=True)
print("Permission Maintenance ajoutee et bouton conditionne.")