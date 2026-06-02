const API = "http://127.0.0.1:8000/api/v1"

//variable qui garde letat actuel de la page
let pageCourante  = 1
let limitCourante = 5
let totalPages    = 1
let recherche     = ""
let filtreClasse  = ""
let filtreSource  = ""

document.addEventListener("DOMContentLoaded", () => {
    chargerEtudiants()
    ecouterEvenements()
})

async function chargerEtudiants() {
    let url = `${API}/etudiants?page=${pageCourante}&limit=${limitCourante}`

    // on recherche , la rechercher existe on le concate a l'url. ${recherche} donne la valeur saisie sur la recherche
    if(recherche)
        url += `&recherche=${recherche}`
    if(filtreClasse)
        url += `&classe=${filtreClasse}`
    if(filtreSource)
        url += `&source=${filtreSource}`

    try{
        const reponse = await fetch(url)
        const donnees = await reponse.json()

        totalPages = donnees.totalPages

          // Afficher le tableau
        afficherTableau(donnees.data)

        // Mettre à jour la pagination
        mettreAJourPagination(donnees.page, donnees.total_pages, donnees.total)

        } catch (erreur) {
            console.error("Erreur chargement:", erreur)
        }
       
}

function afficherTableau(etudiants) {
    const tbody = document.getElementById("tbody")
    tbody.innerHTML = ""

    if (etudiants.length === 0){
        tbody.innerHTML = `
            <tr>
                <td colspan="9" style="text-align:center; padding:20px; color:#999;">
                    Aucun étudiant trouvé
                </td>
            </tr>
        `
        return
    }
    etudiants.forEach(etu => {
        const tr = document.createElement("tr")

        // on verifie si la source est json , on cre une case a cocher
        // sinon on met juste un trait
        const caseCocher = etu.source === "JSON"
        ? `<input type="checkbox" class="coche-json" data-numero="${etu.numero}" />`
            : `<span>—</span>`
        
        const badge = etu.source === "DB"
            ? `<span class="badge-db">DB</span>`
            : `<span class="badge-json">JSON</span>`

        //si la source cest DB on met deux boutons details et archiver
        // sinon si cest Json on met juste Detail
        // Boutons actions — modification et archivage uniquement pour DB
        const actions = etu.source === "DB"
            ? `
                <button class="btn-detail"   onclick="voirDetail('${etu.numero}')">Détail</button>
                <button class="btn-modifier" onclick="ouvrirModalModif('${etu.numero}')">Modifier</button>
                <button class="btn-archiver" onclick="archiverEtudiant('${etu.numero}')">Archiver</button>
              `
            : `<button class="btn-detail" onclick="voirDetail('${etu.numero}')">Détail</button>`

        tr.innerHTML = `
            <td>${caseCocher}</td>
            <td>${etu.code}</td>
            <td>${etu.numero}</td>
            <td class="cellule-editable" data-numero="${etu.numero}" data-champ="nom">${etu.nom}</td>
            <td class="cellule-editable" data-numero="${etu.numero}" data-champ="prenom">${etu.prenom}</td>
            <td class="cellule-editable" data-numero="${etu.numero}" data-champ="classe">${etu.classe}</td>
            <td>${etu.moyenne_generale ?? "—"}</td>
            <td>${badge}</td>
            <td>${actions}</td>
        `
        tbody.appendChild(tr)



    });
     // Écouter les cases à cocher après affichage
    ecouterCasesACocher()

    // Écouter le double-clic pour édition inline
    ecouterEditionInline()


}
function mettreAJourPagination(page, total_pages, total){
    document.getElementById("infoPagination").textContent =
        `Page ${page} / ${total_pages} — ${total} étudiant(s)`

    // Désactiver Précédent si on est à la page 1
    document.getElementById("btnPrev").disabled = (page <= 1)
     // Désactiver Suivant si on est à la dernière page
    document.getElementById("btnNext").disabled = (page >= total_pages)

}

function ecouterCasesACocher(){
    //on recuperer toutes les cases cocher
    const cases = document.querySelectorAll(".coche-json")
    //on parcours le tableau cases
    cases.forEach(coche => {
        coche.addEventListener("change", () => {
            mettreAJourBoutonImport()
        })
    }) 
    //On recupere l'id du case principal pour pouvour cocher toutes les case en meme temp
    const cocheTout = document.getElementById("cocheTout")
    cocheTout.addEventListener("change", (e) =>{
        cases.forEach(c => c.checked = e.target.checked)
        mettreAJourBoutonImport()
    })
}
//Fonction pour mettre a jour le bouton d'import
function mettreAJourBoutonImport(){
    //on recupere toutes les cases cochées a l'aide de (checked)
    const cochees = document.querySelectorAll(".coche-json:checked")
    const nbr = cochees.length

    //on recupere dans le html la ou on avais le nombre le de ligne cochée
    //on le rend dynamique en le remplacant par le nbr
    document.getElementById("nbCoches").textContent = `\${nbr}lignes cochées`
    // on recupere le bouton importer, si le nbr = 0 le disabled deviens True (grisé)
    //sinon il deviens False, il deviens cliquable
    document.getElementById("btnImporter").disabled = (nbr===0)

}

async function importerVersBase() {
    const cochees = document.querySelectorAll(".coche-json:checked")
    //on recupere l'ennsemble des cases coches en haut
    // on declare un tableau numero qui va recevoir , la liste cochees sera tranformé en un tableau manipulable
    //.map(...) dans cela on parcous chaque case coche on recupero l'element invisible devlarer dans le html
    // et cette element contient les numeros, donc on aura une liste de numero
    const numeros = Array.from(cochees).map(c => c.dataset.numero)
    //si la lsite est vide on arrete la fonction
    if (numeros.length === 0) return
    try {
        // on utilise fetch pour envoyer une demande au serveur

        const reponse = await fetch(`${API}/import/json`, {
            method:  "POST",
            headers: { "Content-Type": "application/json" },
            //on cre un dictionnaire de numero et on le  tranforme en un texte brut
            body:    JSON.stringify({ numeros })
        })
        //on stock le message donnée par le serveur sous format json
        const resultat = await reponse.json()

        alert(` ${resultat.message}`)

        // Recharger le tableau
        chargerEtudiants()

    } catch (erreur) {
        console.error("Erreur import:", erreur)
        alert("Erreur lors de l'import")
    }
}


// MODAL MODIFICATION
// 

// Ouvrir le modal et pré-remplir avec les données actuelles
async function ouvrirModalModif(numero) {

    try {
        // Récupérer les données actuelles depuis l'API
        const reponse = await fetch(`${API}/etudiants/${numero}`)
        const etu     = await reponse.json()

        if (etu.erreur) {
            alert("Erreur : " + etu.erreur)
            return
        }

        // Pré-remplir les champs avec les données actuelles
        document.getElementById("modifNumero").value = etu.numero
        document.getElementById("modifCode").value   = etu.code
        document.getElementById("modifNom").value    = etu.nom
        document.getElementById("modifPrenom").value = etu.prenom
        document.getElementById("modifDate").value   = etu.date_naissance
        document.getElementById("modifClasse").value = etu.classe

        // Ouvrir le modal
        document.getElementById("modalModif").classList.remove("hidden")
        document.getElementById("overlay").classList.remove("hidden")

    } catch (erreur) {
        console.error("Erreur ouverture modal modif:", erreur)
    }
}

// Fermer le modal modification
function fermerModalModif() {
    document.getElementById("modalModif").classList.add("hidden")
    document.getElementById("overlay").classList.add("hidden")
}

// Sauvegarder la modification
async function sauvegarderModif() {

    const numero = document.getElementById("modifNumero").value
    const code   = document.getElementById("modifCode").value.trim()
    const nom    = document.getElementById("modifNom").value.trim()
    const prenom = document.getElementById("modifPrenom").value.trim()
    const date   = document.getElementById("modifDate").value.trim()
    const classe = document.getElementById("modifClasse").value.trim()

    // Validation basique
    if (!code || !nom || !prenom || !date || !classe) {
        alert("Tous les champs sont obligatoires")
        return
    }

    try {
        const reponse = await fetch(`${API}/etudiants/${numero}`, {
            method:  "PUT",
            headers: { "Content-Type": "application/json" },
            body:    JSON.stringify({ code, nom, prenom, date_naissance: date, classe })
        })

        const resultat = await reponse.json()

        if (resultat.erreur) {
            alert("Erreur : " + resultat.erreur)
        } else {
            alert("" + resultat.message)
            fermerModalModif()
            chargerEtudiants()
        }

    } catch (erreur) {
        console.error("Erreur modification:", erreur)
    }
}

//fonction pour archiver un etudiant
async function archiverEtudiant(numero) {

    if (!confirm(`Archiver l'étudiant ${numero} ?`)) return

    try {
        const reponse = await fetch(`${API}/etudiants/${numero}/archive`, {
            method: "POST"
        })
        const resultat = await reponse.json()

        if (resultat.erreur) {
            alert("Erreur : " + resultat.erreur)
        } else {
            alert("" + resultat.message)
            chargerEtudiants()
        }

    } catch (erreur) {
        console.error("Erreur archivage:", erreur)
    }
}

// VOIR DÉTAIL D'UN ÉTUDIANT
// 
async function voirDetail(numero) {

    try {
        const reponse = await fetch(`${API}/etudiants/${numero}`)
        const etu     = await reponse.json()

        let matieres = etu.matieres.map(m =>
            `${m.nom_matiere} — Examen: ${m.examen} — Moyenne: ${m.moyenne}`
        ).join("\n")

        alert(
            `${etu.prenom} ${etu.nom}\n` +
            `Classe: ${etu.classe}\n` +
            `Moyenne générale: ${etu.moyenne_generale}\n\n` +
            `Matières:\n${matieres}`
        )

    } catch (erreur) {
        console.error("Erreur détail:", erreur)
    }
}

