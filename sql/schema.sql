Drop table if exists etudiants;
Drop table if exists etudiant_matiere;
Drop table if exists matieres;
Drop table if exists classes;
Drop table if exists notes_devoir;

create table classes (
    id_classe serial Primary key,
    nom_classe Varchar(20) Not NULL
);




CREATE TABLE etudiants (
    id               SERIAL PRIMARY KEY,
    code             VARCHAR(10)  NOT NULL,
    numero           VARCHAR(20)  NOT NULL UNIQUE,
    nom              VARCHAR(100) NOT NULL,
    prenom           VARCHAR(100) NOT NULL,
    date_naissance   VARCHAR(20),
    moyenne_generale NUMERIC(5,2),
    archive          BOOLEAN DEFAULT FALSE,
    id_classe        INTEGER NOT NULL REFERENCES classes(id_classe)
);

CREATE TABLE matieres (
    id_matiere  SERIAL PRIMARY KEY,
    nom_matiere VARCHAR(50) NOT NULL 
);

CREATE TABLE etudiant_matiere (
    id           SERIAL PRIMARY KEY,
    id_etudiant  INTEGER NOT NULL REFERENCES etudiants(id) ON DELETE CASCADE,
    id_matiere   INTEGER NOT NULL REFERENCES matieres(id_matiere) ON DELETE CASCADE,
    examen       NUMERIC(5,2),
    moyenne      NUMERIC(5,2)
);

CREATE TABLE notes_devoir (
    id           SERIAL PRIMARY KEY,
    id_etud_mat  INTEGER NOT NULL REFERENCES etudiant_matiere(id) ON DELETE CASCADE,
    note         NUMERIC(5,2) NOT NULL
);