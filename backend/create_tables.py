import sys
import os
sys.path.append(os.path.dirname(__file__))
from database import get_connection

conn = get_connection()
cur  = conn.cursor()

cur.execute("DROP TABLE IF EXISTS notes_devoir")
cur.execute("DROP TABLE IF EXISTS etudiant_matiere")
cur.execute("DROP TABLE IF EXISTS matieres")
cur.execute("DROP TABLE IF EXISTS etudiants")
cur.execute("DROP TABLE IF EXISTS classes")

cur.execute("""
    CREATE TABLE classes (
        id_classe  SERIAL PRIMARY KEY,
        nom_classe VARCHAR(20) NOT NULL UNIQUE
    )
""")

cur.execute("""
    CREATE TABLE etudiants (
        id             SERIAL PRIMARY KEY,
        code           VARCHAR(10)  NOT NULL,
        numero         VARCHAR(20)  NOT NULL UNIQUE,
        nom            VARCHAR(100) NOT NULL,
        prenom         VARCHAR(100) NOT NULL,
        date_naissance VARCHAR(20),
        archive        BOOLEAN DEFAULT FALSE,
        id_classe      INTEGER NOT NULL REFERENCES classes(id_classe)
    )
""")

cur.execute("""
    CREATE TABLE matieres (
        id_matiere  SERIAL PRIMARY KEY,
        nom_matiere VARCHAR(50) NOT NULL UNIQUE
    )
""")

cur.execute("""
    CREATE TABLE etudiant_matiere (
        id          SERIAL PRIMARY KEY,
        id_etudiant INTEGER NOT NULL REFERENCES etudiants(id) ON DELETE CASCADE,
        id_matiere  INTEGER NOT NULL REFERENCES matieres(id_matiere) ON DELETE CASCADE,
        examen      NUMERIC(5,2),
        UNIQUE (id_etudiant, id_matiere)
    )
""")

cur.execute("""
    CREATE TABLE notes_devoir (
        id          SERIAL PRIMARY KEY,
        id_etud_mat INTEGER NOT NULL REFERENCES etudiant_matiere(id) ON DELETE CASCADE,
        note        NUMERIC(5,2) NOT NULL
    )
""")

conn.commit()
cur.close()
conn.close()

print("Tables créées proprement")