import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const banque = JSON.parse(fs.readFileSync(new URL('../../exercices.json', import.meta.url), 'utf8'));
const stock = new Map();
const windowStub = {
  tr: texte => texte,
  icone: () => '',
  addEventListener() {},
};
const documentStub = {
  head: { appendChild() {} },
  body: { appendChild() {} },
  documentElement: { dataset: {} },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  createElement() { return { style: {}, textContent: '' }; },
};
const context = {
  window: windowStub,
  document: documentStub,
  location: { hostname: 'localhost', search: '' },
  localStorage: {
    getItem: key => stock.has(key) ? stock.get(key) : null,
    setItem: (key, value) => stock.set(key, String(value)),
    removeItem: key => stock.delete(key),
  },
  sessionStorage: { getItem: () => null, setItem() {}, removeItem() {} },
  fetch: async url => {
    assert.equal(url, 'exercices.json');
    return { json: async () => banque };
  },
  alert() {}, confirm: () => true, console,
  setTimeout, clearTimeout, setInterval: () => 1, clearInterval() {},
  URLSearchParams, TextEncoder, Date, Math, JSON, Object, Array, String, Number, Boolean, RegExp, Error, Promise, Set, Map,
};
vm.createContext(context);
vm.runInContext(fs.readFileSync(new URL('../../competences.js', import.meta.url), 'utf8'), context, { filename: 'competences.js' });
const sourceSeances = fs.readFileSync(new URL('../../seances.js', import.meta.url), 'utf8')
  .replace('brancher();', '/* brancher désactivé dans ce test de fonctions */');
vm.runInContext(sourceSeances, context, { filename: 'seances.js' });

const evaluer = code => vm.runInContext(code, context);
const normaliser = values => Array.from(values).sort();
const nombreExercices = html => (html.match(/data-exo=/g) || []).length;

// Rendu réel de htmlCreer avec la banque réelle.
let html = await evaluer('htmlCreer()');
assert.match(html, /Filtrer par compétences cycle 4/);
assert.match(html, /data-competence="programmation.logique"/);
assert.equal(nombreExercices(html), 134);

// Un objectif précis filtre le rendu, sans modifier les autres données de la banque.
evaluer('brouillon.competences = ["programmation.logique"]');
html = await evaluer('htmlCreer()');
assert.equal(nombreExercices(html), 3);
assert.match(html, /data-exo="B.4"/);
assert.match(html, /data-exo="B.5"/);
assert.match(html, /data-exo="B.6"/);
assert.doesNotMatch(html, /data-exo="1.1"/);
assert.match(html, /Tout sélectionner/);

// Les cases d’objectif et de grande compétence alimentent le même état persistant.
evaluer('brouillon.competences = []');
context.cibleObjectif = { dataset: { competence: 'programmation.logique' }, checked: true };
evaluer('changerFiltreCompetence(cibleObjectif, () => {})');
assert.deepEqual(normaliser(evaluer('brouillon.competences')), ['programmation.logique']);
context.cibleGroupe = {
  dataset: { competenceGroupe: 'programmation' }, checked: true,
  closest: () => ({ querySelectorAll: () => [
    { dataset: { competence: 'programmation.logique' } },
    { dataset: { competence: 'programmation.sequence' } },
  ] }),
};
evaluer('changerFiltreCompetence(cibleGroupe, () => {})');
assert.deepEqual(normaliser(evaluer('brouillon.competences')), ['programmation.logique', 'programmation.sequence']);
context.cibleGroupe.checked = false;
evaluer('changerFiltreCompetence(cibleGroupe, () => {})');
assert.deepEqual(normaliser(evaluer('brouillon.competences')), []);

// lireFormulaire ne perd pas les exercices cochés qui ne sont plus visibles.
const cases = [
  { dataset: { exo: 'B.5' }, checked: false },
  { dataset: { exo: 'B.6' }, checked: true },
];
context.fauxFormulaire = {
  querySelector: () => null,
  querySelectorAll: selector => selector === 'input[data-exo]' ? cases : [],
};
evaluer('brouillon.choisis = ["1.1", "B.5", "R5.1"]; lireFormulaire(fauxFormulaire)');
assert.deepEqual(normaliser(evaluer('brouillon.choisis')), ['1.1', 'B.6', 'R5.1']);

// Le bouton « tout » agit sur le filtre courant et préserve les choix hors filtre.
// Après chaque action, la vraie fenêtre est réaffichée : ne pas réutiliser les anciennes cases.
context.fauxFormulaire.querySelectorAll = () => [];
evaluer('brouillon.choisis = ["1.1"]; brouillon.competences = ["programmation.logique"]');
await evaluer('actionCreer({ dataset: { a: "tout-filtre" } }, fauxFormulaire, () => {})');
assert.deepEqual(normaliser(evaluer('brouillon.choisis')), ['1.1', 'B.4', 'B.5', 'B.6']);
await evaluer('actionCreer({ dataset: { a: "tout-filtre" } }, fauxFormulaire, () => {})');
assert.deepEqual(normaliser(evaluer('brouillon.choisis')), ['1.1']);

// construireSeance copie bien les tags dans le fichier de séance.
evaluer('brouillon.titre = "Test compétences"; brouillon.groupes = "Groupe 1 : Léa"; brouillon.choisis = ["B.5"]');
const seance = await evaluer('construireSeance()');
assert.equal(seance.exercices.length, 1);
assert.ok(seance.exercices[0].competences.includes('programmation.logique'));

// Un ancien brouillon sans propriété competences reste utilisable sans filtre.
evaluer('delete brouillon.competences; brouillon.choisis = []');
html = await evaluer('htmlCreer()');
assert.equal(nombreExercices(html), 134);

console.log('OK — htmlCreer, filtre réel, cases masquées, tout-filtre et construction de séance');
