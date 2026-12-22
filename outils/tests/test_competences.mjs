import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';

const source = fs.readFileSync(new URL('../../competences.js', import.meta.url), 'utf8');
const banque = JSON.parse(fs.readFileSync(new URL('../../exercices.json', import.meta.url), 'utf8'));
const context = { window: {}, console, Set, Map, Array, Object, JSON };
vm.createContext(context);
vm.runInContext(source, context, { filename: 'competences.js' });
const api = context.window.competencesCycle4;
assert.ok(api, 'API de filtrage exposée');

const normaliser = values => Array.from(values).sort();
const ids = selection => normaliser(api.idsExercices(api.filtrerBanque(banque, selection)));
const tous = ids([]);
assert.equal(tous.length, 134, 'sans filtre, toute la banque reste visible');
assert.strictEqual(api.filtrerBanque(banque, []), banque, 'sans filtre, la banque est réutilisée');
assert.equal(api.groupes(banque).length, 7);
assert.equal(api.objectifs(banque).length, 32);

// Un objectif précis ne remonte que les exercices qui le portent.
const logiques = ids(['programmation.logique']);
assert.deepEqual(logiques, ['B.4', 'B.5', 'B.6']);
assert.ok(!logiques.includes('1.1'));

// Une grande compétence inclut tous ses objectifs, sans modifier la banque source.
const avant = JSON.stringify(banque);
const programmation = ids(['programmation']);
assert.ok(programmation.includes('1.1'));
assert.ok(programmation.includes('B.5'));
assert.ok(!programmation.includes('R5.1'));
assert.ok(!programmation.includes('C4.6'));
assert.equal(JSON.stringify(banque), avant, 'le filtrage ne modifie pas la banque');

// Plusieurs compétences forment une union et un exercice peut porter plusieurs objectifs.
const union = ids(['programmation.logique', 'objets.chiffrement']);
assert.ok(union.includes('B.5'));
assert.ok(union.includes('C4.8'));
assert.ok(!union.includes('1.1'));
assert.ok(ids(['chaines.information']).includes('C4.3'));
assert.ok(ids(['programmation.evenement']).includes('C4.3'));
assert.deepEqual(ids(['identifiant-inconnu']), [], 'une sélection inconnue ne réaffiche pas toute la banque');

// Les cases masquées et les boutons « tout » ne font pas perdre la sélection.
let selection = ['1.1', 'B.5', 'R5.1'];
selection = api.selectionApresCases(selection, [{ id: 'B.5', checked: false }, { id: 'B.6', checked: true }]);
assert.deepEqual(normaliser(selection), ['1.1', 'B.6', 'R5.1']);
selection = api.basculerSelection(selection, ['B.6', 'B.4']);
assert.deepEqual(normaliser(selection), ['1.1', 'B.4', 'B.6', 'R5.1']);
selection = api.basculerSelection(selection, ['B.6', 'B.4']);
assert.deepEqual(normaliser(selection), ['1.1', 'R5.1']);
assert.deepEqual(normaliser(api.basculerSelection(['1.1'], [])), ['1.1']);

console.log('OK — référentiel, filtres précis/groupes/union et conservation des sélections');
