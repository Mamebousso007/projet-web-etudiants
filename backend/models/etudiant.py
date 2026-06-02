from pydantic import BaseModel
from typing import List

class NoteMatiere(BaseModel):
    nom_matiere: str
    examen: float
    notes_devoir: List[float]


class EtudiantCreate(BaseModel):
    code:           str
    numero:         str
    nom:            str
    prenom:         str
    date_naissance: str
    classe:         str
    matieres:       List[NoteMatiere]

class EtudiantUpdate(BaseModel):
    code:           str
    nom:            str
    prenom:         str
    date_naissance: str
    classe:         str

#  Modèle pour l'import JSON vers DB 
class ImportJson(BaseModel):
    numeros: List[str]  # liste des numéros à importer