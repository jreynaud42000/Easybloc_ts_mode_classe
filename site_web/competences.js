/* Filtres du référentiel cycle 4, partagés par l'interface et les tests.
   Les exercices portent des identifiants d'objectifs précis ; une grande compétence
   sélectionnée est étendue à tous ses objectifs. Plusieurs sélections forment une union. */
(function (racine) {
    'use strict';

    const groupes = banque => (banque && banque.referentiel_competences &&
        Array.isArray(banque.referentiel_competences.competences)) ? banque.referentiel_competences.competences : [];

    function objectifs(banque) {
        const resultat = [];
        for (const groupe of groupes(banque)) {
            for (const objectif of groupe.objectifs || []) {
                resultat.push(Object.assign({}, objectif, {
                    competenceId: groupe.id,
                    competenceTitre: groupe.titre,
                    competenceReference: groupe.reference,
                }));
            }
        }
        return resultat;
    }

    function idsObjectifsSelectionnes(banque, selection) {
        const choisis = new Set(selection || []);
        const ids = new Set();
        for (const groupe of groupes(banque)) {
            const groupeChoisi = choisis.has(groupe.id);
            for (const objectif of groupe.objectifs || []) {
                if (groupeChoisi || choisis.has(objectif.id)) ids.add(objectif.id);
            }
        }
        return ids;
    }

    function exerciceCorrespond(exercice, ids) {
        return !ids || ids.size === 0 || (Array.isArray(exercice.competences) &&
            exercice.competences.some(id => ids.has(id)));
    }

    /* Ne modifie pas la banque : les niveaux vides sont simplement masqués. */
    function filtrerBanque(banque, selection) {
        const active = Array.isArray(selection) && selection.length > 0;
        if (!active) return banque;
        const ids = idsObjectifsSelectionnes(banque, selection);
        return Object.assign({}, banque, {
            niveaux: (banque.niveaux || []).map(niveau => Object.assign({}, niveau, {
                exercices: (niveau.exercices || []).filter(exercice => ids.size > 0 && exerciceCorrespond(exercice, ids)),
            })).filter(niveau => niveau.exercices.length > 0),
        });
    }

    function idsExercices(banque) {
        const ids = [];
        for (const niveau of banque.niveaux || []) {
            for (const exercice of niveau.exercices || []) ids.push(exercice.id);
        }
        return ids;
    }

    /* Met à jour seulement les cases visibles ; les autres choix sont conservés. */
    function selectionApresCases(selection, cases) {
        const visibles = new Set(cases.map(c => c.id));
        const coches = new Set(cases.filter(c => c.checked).map(c => c.id));
        return Array.from(new Set((selection || []).filter(id => !visibles.has(id)).concat(Array.from(coches))));
    }

    /* Boutons « tout » : bascule les IDs affichés sans toucher aux choix masqués. */
    function basculerSelection(selection, ids) {
        const courants = selection || [];
        const tous = ids.length > 0 && ids.every(id => courants.includes(id));
        return tous ? courants.filter(id => !ids.includes(id)) : Array.from(new Set(courants.concat(ids)));
    }

    racine.competencesCycle4 = { groupes, objectifs, idsObjectifsSelectionnes, exerciceCorrespond, filtrerBanque, idsExercices,
        selectionApresCases, basculerSelection };
})(typeof window !== 'undefined' ? window : globalThis);
