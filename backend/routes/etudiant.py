import json
import os
from fastapi import APIRouter, Query
from database import get_connection
from models.etudiant import *

router = APIRouter()

# on charge le fichier JSON
json_path = os.path.join(os.path.dirname(__file__), "..", "data", "valides.json")
with open(json_path, "r", encoding="utf-8") as f:
    json_data = json.load(f)


# GET /api/v1/etudiants

@router.get("/etudiants")
def get_etudiants(page:  int = Query(1, ge=1), limit: int = Query(5, ge=1, le=50) ):
    offset = (page - 1) * limit

    conn = get_connection()
    cur  = conn.cursor()
 
    cur.execute("""
        SELECT
            e.id,
            e.code,
            e.numero,
            e.nom,
            e.prenom,
            e.date_naissance,
            e.archive,
            c.nom_classe
        FROM etudiants e
        JOIN classes c ON c.id_classe = e.id_classe
        WHERE e.archive = FALSE
        ORDER BY e.id
    """)
    rows = cur.fetchall()
    cur.close()
    conn.close()

    # les données reçus de la base postgres sont au format  liste de Tuples, on va les transformer dans des 
    # dictionnaires de liste
    db_list = []
    for row in rows:
        db_list.append({
            "id":             row[0],
            "code":           row[1],
            "numero":         row[2],
            "nom":            row[3],
            "prenom":         row[4],
            "date_naissance": row[5],
            "archive":        row[6],
            "classe":         row[7],
            "source":         "DB"
        })

    # on recupere les  Numéros qui sont en DB
    numeros_db = {e["numero"] for e in db_list}

    # on verifie si les donnes du fichiers dont leurs numero ne trouve pas dans la base
    json_list = []
    for etu in json_data:
        if etu["numero"] not in numeros_db:
            json_list.append({
                "id":             None,
                "code":           etu["code"],
                "numero":         etu["numero"],
                "nom":            etu["nom"],
                "prenom":         etu["prenom"],
                "date_naissance": etu["date_naissance"],
                "archive":        False,
                "classe":         etu["classe"],
                "source":         "JSON"
            })

    # ── Fusion + pagination 
    tous      = db_list + json_list
    total     = len(tous)
    page_data = tous[offset: offset + limit]

    return {
        "page":        page,
        "limit":       limit,
        "total":       total,
        "total_pages": (total + limit - 1) // limit,
        "data":        page_data
    }



# GET /api/v1/etudiants/{etudiant_id}

#recuperer un etudiant par son numero
@router.get("/etudiants/{numero}")
def get_etudiant_by_numero(numero: str):

    # on  Chercher d'abord dans PostgreSQL 
    conn = get_connection()
    cur  = conn.cursor()

    cur.execute("""
        SELECT
            e.id,
            e.code,
            e.numero,
            e.nom,
            e.prenom,
            e.date_naissance,
            
            c.nom_classe
        FROM etudiants e
        JOIN classes c ON c.id_classe = e.id_classe
        WHERE e.numero = %s and e.archive = False
    """, (numero,))

    row = cur.fetchone()

    if row:
        #  Trouvé en DB 
        etudiant = {
            "id":             row[0],
            "code":           row[1],
            "numero":         row[2],
            "nom":            row[3],
            "prenom":         row[4],
            "date_naissance": row[5],
            "classe":         row[6],
            "source":         "DB",
            "matieres":       []
        }

        #On selectionne le nom de la matiere et la note d'examen. Matières + notes 
        cur.execute("""
            SELECT em.id, m.nom_matiere, em.examen
            FROM etudiant_matiere em
            JOIN matieres m ON m.id_matiere = em.id_matiere
            WHERE em.id_etudiant = %s
            ORDER BY m.nom_matiere
        """, (row[0],))

        matieres       = cur.fetchall()
        somme_moyennes = 0
        nb_matieres    = 0

        for mat in matieres:
            id_etud_mat = mat[0]
            nom_matiere = mat[1]
            examen      = float(mat[2]) if mat[2] else 0

            cur.execute("""
                SELECT note FROM notes_devoir
                WHERE id_etud_mat = %s ORDER BY id
            """, (id_etud_mat,))

            notes           = [float(n[0]) for n in cur.fetchall()]
            moy_devoirs     = sum(notes) / len(notes) if notes else 0
            moyenne_matiere = round((moy_devoirs + 2 * examen) / 3, 2)

            somme_moyennes += moyenne_matiere
            nb_matieres    += 1

            etudiant["matieres"].append({
                "nom_matiere":  nom_matiere,
                "examen":       examen,
                "notes_devoir": notes,
                "moyenne":      moyenne_matiere
            })

        etudiant["moyenne_generale"] = round(somme_moyennes / nb_matieres, 2) if nb_matieres > 0 else None

        cur.close()
        conn.close()
        return etudiant

    cur.close()
    conn.close()

    # ── Pas trouvé en DB chercher dans JSON ─────────────
    for etu in json_data:
        if etu["numero"] == numero:

            matieres       = []
            somme_moyennes = 0
            nb_matieres    = 0

            for mat in etu["matieres"]:
                notes       = [float(n) for n in mat["Note_devoir"]]
                examen      = float(mat["Examen"])
                moy_devoirs = sum(notes) / len(notes) if notes else 0
                moyenne     = round((moy_devoirs + 2 * examen) / 3, 2)

                somme_moyennes += moyenne
                nb_matieres    += 1

                matieres.append({
                    "nom_matiere":  mat["Matiere"],
                    "examen":       examen,
                    "notes_devoir": notes,
                    "moyenne":      moyenne
                })

            return {
                "id":               None,
                "code":             etu["code"],
                "numero":           etu["numero"],
                "nom":              etu["nom"],
                "prenom":           etu["prenom"],
                "date_naissance":   etu["date_naissance"],
                "archive":          False,
                "classe":           etu["classe"],
                "source":           "JSON",
                "moyenne_generale": round(somme_moyennes / nb_matieres, 2) if nb_matieres > 0 else None,
                "matieres":         matieres
            }

    return {"erreur": "Etudiant introuvable"}

@router.post("/etudiants")
def ajouterEtudiant(etu: EtudiantCreate):

    conn = get_connection()
    cur  = conn.cursor()

    # Vérifier doublon numero 
    cur.execute(
        "SELECT id FROM etudiants WHERE numero = %s",
        (etu.numero,)
    )
    if cur.fetchone():
        cur.close()
        conn.close()
        return {"erreur": f"Le numéro {etu.numero} existe déjà"}

    #
    # ON CONFLICT DO NOTHING car nom_classe est UNIQUE
    # si 6emA existe déjà on ignore, on récupère juste son id
    cur.execute("""
        INSERT INTO classes (nom_classe)
        VALUES (%s)
        ON CONFLICT (nom_classe) DO NOTHING
    """, (etu.classe,))

    cur.execute(
        "SELECT id_classe FROM classes WHERE nom_classe = %s",
        (etu.classe,)
    )
    id_classe = cur.fetchone()[0]

    #  Etudiant 
    cur.execute("""
        INSERT INTO etudiants
            (code, numero, nom, prenom, date_naissance, archive, id_classe)
        VALUES (%s, %s, %s, %s, %s, FALSE, %s)
        RETURNING id
    """, (
        etu.code,
        etu.numero,
        etu.nom,
        etu.prenom,
        etu.date_naissance,
        id_classe
    ))
    id_etudiant = cur.fetchone()[0]

    # Matières + note
    somme_moyennes = 0
    nb_matieres    = 0

    for mat in etu.matieres:

        # ON CONFLICT DO NOTHING car nom_matiere est UNIQUE
        # Math existe une seule fois dans la table matieres
        cur.execute("""
            INSERT INTO matieres (nom_matiere)
            VALUES (%s)
            ON CONFLICT (nom_matiere) DO NOTHING
        """, (mat.nom_matiere,))

        cur.execute(
            "SELECT id_matiere FROM matieres WHERE nom_matiere = %s",
            (mat.nom_matiere,)
        )
        id_matiere = cur.fetchone()[0]

        # UNIQUE (id_etudiant, id_matiere) garantit qu'un étudiant
        # ne peut pas avoir la même matière deux fois
        cur.execute("""
            INSERT INTO etudiant_matiere (id_etudiant, id_matiere, examen)
            VALUES (%s, %s, %s)
            RETURNING id
        """, (id_etudiant, id_matiere, mat.examen))
        id_etud_mat = cur.fetchone()[0]

        # Notes de devoir
        for note in mat.notes_devoir:
            cur.execute("""
                INSERT INTO notes_devoir (id_etud_mat, note)
                VALUES (%s, %s)
            """, (id_etud_mat, note))

        # Calcul moyenne matière
        moy_devoirs     = sum(mat.notes_devoir) / len(mat.notes_devoir) if mat.notes_devoir else 0
        moyenne_matiere = round((moy_devoirs + 2 * mat.examen) / 3, 2)

        somme_moyennes += moyenne_matiere
        nb_matieres    += 1

    # ── 5. Moyenne générale 
    moyenne_generale = round(somme_moyennes / nb_matieres, 2) if nb_matieres > 0 else None

    # Commit 
    conn.commit()
    cur.close()
    conn.close()

    return {
        "message":          "Etudiant ajouté avec succès",
        "id":               id_etudiant,
        "numero":           etu.numero,
        "moyenne_generale": moyenne_generale,
        "source":           "DB"
    }


@router.put("/etudiants/{numero}")
def modifierEtudiant(numero: str, etu: EtudiantUpdate):
    conn = get_connection()
    cur = conn.cursor()
    #on selectionne l'etudiant qui a ce numero donnée
    cur.execute(
        "SELECT id FROM etudiants WHERE numero = %s",
        (numero,)
    )
    #on recupere cette ligne
    row = cur.fetchone()

    #on verifie si la ligne existe dans la base ou pas
    if not row:
        cur.close()
        conn.close()
        return {"erreur": f"Le numéro {etu.numero} n'existe pas dans la base"}

    id_etudiant = row[0]
    #on insere dans classe
    cur.execute("""
        INSERT INTO classes (nom_classe)
        VALUES (%s)
        ON CONFLICT (nom_classe) DO NOTHING
    """, (etu.classe,))  


    cur.execute(
            "SELECT id_classe FROM classes WHERE nom_classe = %s",
            (etu.classe,)
        )
    id_classe = cur.fetchone()[0]
    

    cur.execute("""
            Update etudiants 
                set
                    code = %s, nom = %s, prenom = %s, date_naissance = %s, id_classe = %s
                where numero = %s
                """, 
                (
                    etu.code, etu.nom, etu.prenom, etu.date_naissance, id_classe, numero
                ))
    
    conn.commit()
    cur.close()
    conn.close()

    return {
        "message": "Etudiant modifié avec succès",
        "numero":  numero,
        "source":  "DB"
    }


@router.post("/etudiants/{numero}/archive")
def archiverEtudiant(numero: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
            Select id, archive from etudiants where numero = %s
                """, (numero,))
    row = cur.fetchone()

    if not row:
        cur.close()
        conn.close()
        return {"erreur": f"Le numéro {numero} n'existe pas dans la base"}

    if row[1] == True:
        cur.close()
        conn.close()
        return {"erreur": f"L'Etudiant avec le numéro {numero} est deja archivé"}
    
    cur.execute("""
            update etudiants 
            set 
                archive = True
            where numero = %s
                """, (numero,))

    conn.commit()
    cur.close()
    conn.close()

    return {
        "message": "Etudiant archivé avec succès",
        "numero":  numero,
        "archive": True
    }

@router.post("/etudiants/{numero}/restore")
def restaurerEtudiant(numero: str):
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
            Select id, archive from etudiants where numero = %s
                """, (numero,))
    row = cur.fetchone()

    if not row:
        cur.close()
        conn.close()
        return {"erreur": f"Le numéro {numero} n'existe pas dans la base"}

    if row[1] == False:
        cur.close()
        conn.close()
        return {"erreur": f"L'Etudiant avec le numéro {numero} n'est pas archivé"}
    
    cur.execute("""
            update etudiants 
            set 
                archive = False
            where numero = %s
                """, (numero,))
    
    conn.commit()
    cur.close()
    conn.close()

    return {
        "message": "Etudiant restauré avec succès",
        "numero":  numero,
        "archive": True
    }

@router.get("/archives")
def getArchives():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
            Select e.id, e.code, e.numero, e.nom, e.prenom, e.date_naissance, c.nom_classe 
            from etudiants e join classes c on e.id_classe = c.id_classe
            where e.archive = True
            order by e.nom
                """)
    
    rows = cur.fetchall()

    cur.close()
    conn.close()

    archives = []
    for row in rows:
        archives.append({
            "id": row[0],
            "code": row[1],
            "numero": row[2],
            "nom": row[3],
            "prenom": row[4],
            "date_naissance": row[5],
            "classe": row[6],
            "archive": True,
            "source": "DB"

        })
            
  

    return {
        "total":   len(archives),
        "data":    archives
    }

@router.post("/import/json")
def importerDepuisJson(data: ImportJson):
    conn = get_connection()
    cur = conn.cursor()

    # on garde les numéros importés
    importes  = []   
    # numéros ignorés (doublon)
    ignores   = []   
    # numéros pas trouvés dans le JSON
    introuvables = [] 

    for numero in data.numeros:
        
        etu = None
        for e in json_data:
            if e["numero"] == numero:
                etu = e
                break

        if not etu:
            introuvables.append(numero)
            continue

        cur.execute(
            "Select id from etudiants where numero = %s",
            (numero, )
        )   
        if cur.fetchone():
            ignores.append(numero)
            continue


        cur.execute("""
                Insert into classes (nom_classe)
                values (%s)
                ON CONFLICT (nom_classe) DO NOTHING
                    """, (etu["classe"],))
  
        cur.execute(
            "Select id_classe from classes where nom_classe = %s", (etu["classe"],)
        )
        id_classe = cur.fetchone()[0]

        cur.execute("""
                INSERT INTO etudiants
                    (code, numero, nom, prenom, date_naissance, archive, id_classe)
                VALUES (%s, %s, %s, %s, %s, FALSE, %s)
                RETURNING id
                    """,
                    (etu["code"],
                    etu["numero"],
                    etu["nom"],
                    etu["prenom"],
                    etu["date_naissance"],
                    id_classe
                    ))
       
        id_etudiant = cur.fetchone()[0]
    

        
        for mat in etu["matieres"]:

            cur.execute("""
                    Insert into matieres (nom_matiere)
                    values (%s)
                    On Conflict (nom_matiere) do nothing
                        """, (mat["Matiere"],))
            cur.execute(
                "Select id_matiere from matieres where nom_matiere = %s", 
                (mat["Matiere"],)
            )
            id_matiere = cur.fetchone()[0]

            cur.execute("""
                    insert into etudiant_matiere (id_etudiant, id_matiere, examen)
                    values (%s,%s,%s)
                    Returning id
                    
                        """, (id_etudiant, id_matiere, mat["Examen"]))
            id_etu_mat = cur.fetchone()[0]

            for note in mat["Note_devoir"]:
                cur.execute("""
                        insert into notes_devoir (id_etud_mat, note)
                        values (%s,%s)
                            """, (id_etu_mat, float(note)))

        importes.append(numero)     

    conn.commit()
    cur.close()
    conn.close()

    return {
        "message":       f"{len(importes)} étudiant(s) importé(s)",
        "importes":      importes,
        "ignores":       ignores,       
        "introuvables":  introuvables   
    }


    
    




    