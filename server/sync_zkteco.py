import pyodbc
import sqlite3
from pathlib import Path
from datetime import datetime

MDB = Path(
    r"C:\Projets\enoumeco\server\zkteco_copy.mdb"
)
DB = Path(
    r"C:\Projets\enoumeco\server\enoumeco.db"
)

chaine = (
    "DRIVER={Microsoft Access Driver"
    " (*.mdb, *.accdb)};DBQ="
    + str(MDB)
    + ";"
)

conn = pyodbc.connect(chaine)
cur = conn.cursor()

cur.execute(
    "SELECT USERID, Badgenumber"
    " FROM USERINFO"
)
users = {
    u[0]: u[1]
    for u in cur.fetchall()
}

cur.execute(
    "SELECT USERID, CHECKTIME,"
    " CHECKTYPE FROM CHECKINOUT"
)
pointages = cur.fetchall()
conn.close()

conn2 = sqlite3.connect(
    str(DB)
)
cur2 = conn2.cursor()
cur2.execute(
    "CREATE TABLE IF NOT EXISTS"
    " zkteco_pointages ("
    " id INTEGER PRIMARY KEY"
    " AUTOINCREMENT,"
    " matricule TEXT NOT NULL,"
    " date_pointage TEXT NOT NULL,"
    " heure TEXT NOT NULL,"
    " type_pointage TEXT,"
    " UNIQUE(matricule, heure)"
    ")"
)
conn2.commit()

importes = 0
for p in pointages:
    userid, checktime, checktype = p
    badge = users.get(userid)
    if not badge:
        continue
    date_str = (
        checktime.strftime(
            "%Y-%m-%d"
        )
    )
    heure_str = (
        checktime.strftime(
            "%H:%M:%S"
        )
    )
    cur2.execute(
        "INSERT OR IGNORE INTO"
        " zkteco_pointages"
        " (matricule,"
        " date_pointage, heure,"
        " type_pointage)"
        " VALUES (?, ?, ?, ?)",
        (
            badge, date_str,
            heure_str, checktype,
        ),
    )
    if cur2.rowcount > 0:
        importes += 1
conn2.commit()

jours = [
    "lundi", "mardi",
    "mercredi", "jeudi",
    "vendredi",
]

cur2.execute(
    "SELECT id, matricule, date"
    " FROM evaluations_ponctualites"
)
evals = cur2.fetchall()

mis_a_jour = 0
for e in evals:
    mat = e[1]
    date_eval = (
        e[2][:10] if e[2] else None
    )
    if not date_eval:
        continue
    cur2.execute(
        "SELECT MIN(heure),"
        " MAX(heure)"
        " FROM zkteco_pointages"
        " WHERE matricule = ?"
        " AND date_pointage = ?",
        (mat, date_eval),
    )
    r = cur2.fetchone()
    if not r or not r[0]:
        continue
    entree = r[0][:5]
    sortie = r[1][:5]
    d = datetime.strptime(
        date_eval, "%Y-%m-%d"
    )
    if d.weekday() > 4:
        continue
    jour = jours[d.weekday()]
    h1 = entree.split(":")
    h2 = sortie.split(":")
    minutes = (
        int(h2[0]) * 60
        + int(h2[1])
        - int(h1[0]) * 60
        - int(h1[1])
    )
    if minutes < 0:
        minutes = 0
    cur2.execute(
        "UPDATE evaluations_ponctualites"
        " SET heure_entree_"
        + jour + " = ?,"
        " heure_sortie_"
        + jour + " = ?,"
        " minutes_" + jour + " = ?"
        " WHERE matricule = ?",
        (
            entree, sortie, minutes,
            mat,
        ),
    )
    mis_a_jour += 1
conn2.commit()
conn2.close()

print(
    "[OK] Pointages importes :"
    " " + str(importes)
)
print(
    "[OK] Evaluations mises a"
    " jour : " + str(mis_a_jour)
)
