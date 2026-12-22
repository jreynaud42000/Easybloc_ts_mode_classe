import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const source = fs.readFileSync(new URL('../../exercices.js', import.meta.url), 'utf8');
const stock = new Map();
const documentStub = {
  documentElement: { dataset: {} },
  head: { appendChild() {} },
  body: { appendChild() {} },
  querySelector() { return null; },
  querySelectorAll() { return []; },
  addEventListener() {},
  createElement() { return { style: {}, textContent: '' }; },
};
const windowStub = {
  workspace: null,
  icone() { return ''; },
  addEventListener() {},
  extensionActive() { return true; },
};
const context = {
  window: windowStub,
  document: documentStub,
  localStorage: {
    getItem(k) { return stock.has(k) ? stock.get(k) : null; },
    setItem(k, v) { stock.set(k, String(v)); },
    removeItem(k) { stock.delete(k); },
  },
  fetch: async () => { throw new Error('fetch non utilisé dans ce test'); },
  alert() {},
  confirm() { return true; },
  console,
  setTimeout,
  clearTimeout,
  setInterval() { return 1; },
  clearInterval() {},
  Date,
  Math,
  JSON,
  Object,
  Array,
  String,
  Number,
  Boolean,
  RegExp,
  Error,
  Promise,
};
vm.createContext(context);
vm.runInContext(source, context, { filename: 'exercices.js' });
const api = windowStub.exercicesTest;
assert.ok(api, 'API de test exposée');

const exercice = (validation, regle = { bloc: 'exemple' }, points = 2) => ({
  points,
  regle,
  cycle4: { validation },
});

// Une structure correcte est signalée, mais ne rapporte pas de réussite comportementale.
let decision = api.decisionValidation(exercice('structure'), true, 1);
assert.equal(decision.etat, 'structure');
assert.equal(decision.ok, null);
assert.equal(decision.points, 0);
assert.equal(decision.aCorriger, true);
assert.equal(decision.structureOk, true);

// Seul un fait exécuté valide automatiquement le comportement et les points dégressifs.
for (const [essais, points] of [[1, 2], [2, 1.5], [3, 1]]) {
  decision = api.decisionValidation(exercice('comportement'), true, essais);
  assert.equal(decision.etat, 'reussi');
  assert.equal(decision.ok, true);
  assert.equal(decision.points, points);
  assert.equal(decision.aCorriger, false);
}

// Une activité d’analyse reste une remise à corriger, même si une règle est présente.
decision = api.decisionValidation(exercice('enseignant'), true, 1);
assert.equal(decision.etat, 'remis');
assert.equal(decision.aCorriger, true);
assert.equal(decision.points, 0);

// Les échecs et les nouvelles tentatives conservent leur comportement historique.
assert.equal(api.decisionValidation(exercice('structure'), false, 1).etat, 'retente');
assert.equal(api.decisionValidation(exercice('structure'), false, 3).etat, 'echec');

// Compatibilité des anciennes séances sans métadonnées cycle 4.
assert.equal(api.validationDe({ regle: { bloc: 'exemple' } }), 'structure');
assert.equal(api.validationDe({ regle: { reseau: { mqtt_remis: { sujet: 'x' } } } }), 'comportement');
assert.equal(api.validationDe({}), 'enseignant');

// R3.5 : la solution dépend de la carte active dans le multi-éditeur.
const solutions = {
  solution: { blocks: ['carte 1 historique'] },
  solutions_par_carte: {
    'Carte 1': { blocks: ['publication'] },
    'Carte 2': { blocks: ['abonnement'] },
  },
};
documentStub.documentElement.dataset.editeur = '2';
assert.deepEqual(api.solutionDe(solutions).blocks, ['abonnement']);
documentStub.documentElement.dataset.editeur = '1';
assert.deepEqual(api.solutionDe(solutions).blocks, ['publication']);
documentStub.documentElement.dataset.editeur = '';
assert.deepEqual(api.solutionDe(solutions).blocks, ['carte 1 historique']);

// Le contexte pédagogique est visible et échappe le HTML fourni par les données.
const html = api.cycle4Html({
  regle: null,
  cycle4: {
    validation: 'enseignant', classe: '3e', objectif: 'Analyser <un OST>',
    protocole: 'Mesurer puis comparer', reference: 'PDF p. 59',
  },
});
assert.match(html, /Cycle 4/);
assert.match(html, /Analyser &lt;un OST&gt;/);
assert.match(html, /Mesurer puis comparer/);
assert.match(html, /PDF p. 59/);

// Intégration : demarrerEvaluation + validerEval avec un vrai bloc Blockly simulé.
const blocAttendu = {
  type: 'attendu', inputList: [],
  getDescendants() { return []; },
  getRootBlock() { return this; },
  getParent() { return null; },
  getFieldValue() { return null; },
};
windowStub.workspace = { getAllBlocks: () => [blocAttendu], addChangeListener() {} };
context.fetch = async () => ({
  ok: true,
  json: async () => ({ niveaux: [{ id: 'test', titre: 'Test', exercices: [
    { id: 'S', titre: 'Structure', points: 2, regle: { bloc: 'attendu' }, cycle4: { validation: 'structure' } },
    { id: 'C', titre: 'Comportement', points: 2, regle: { bloc: 'attendu' }, cycle4: { validation: 'comportement' } },
    { id: 'E', titre: 'Enseignant', points: 2, regle: { bloc: 'attendu' }, cycle4: { validation: 'enseignant' } },
  ] }] }),
});
for (const nom of ['espaceDe', 'afficherPanneau', 'garderEval', 'memoriserProgramme']) context[nom] = () => {};
context.confirmerRemplacement = () => true;
await api.chargerExercices();

api.demarrerEvaluation(['S'], 0);
api.validerEval();
let session = api.etat().session;
assert.equal(session.etat, 'structure');
assert.equal(session.resultats[0].aCorriger, true);
assert.equal(session.resultats[0].structureOk, true);
assert.equal(session.resultats[0].points, 0);

api.demarrerEvaluation(['C'], 0);
api.validerEval();
session = api.etat().session;
assert.equal(session.etat, 'reussi');
assert.equal(session.resultats[0].ok, true);
assert.equal(session.resultats[0].points, 2);
assert.equal(session.resultats[0].aCorriger, false);

api.demarrerEvaluation(['E'], 0);
api.validerEval();
session = api.etat().session;
assert.equal(session.etat, 'remis');
assert.equal(session.resultats[0].aCorriger, true);
assert.equal(session.resultats[0].points, 0);

console.log('OK — décisions, intégration validerEval, compatibilité et solutions par carte');
