// verifier.mjs : controles en LECTURE SEULE utilises par les agents de .claude/agents (dec. 2026).
//
//   node outils/verifier.mjs fiches       fiches d'aide francaises et anglaises
//   node outils/verifier.mjs traduction   dictionnaire anglais
//   node outils/verifier.mjs exercices    banque d'exercices
//   node outils/verifier.mjs miroir       site_web/ identique a la racine
//   node outils/verifier.mjs              tout
//
// « ERREUR » : a corriger (code de sortie 1). « A VOIR » : a juger par un humain ou par l'agent.
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

const RACINE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const lire = f => fs.readFileSync(path.join(RACINE, f), 'utf8');
let erreurs = 0;
function dire(niveau, message, liste) {
  if (liste && !liste.length) return;
  if (niveau === 'ERREUR') erreurs += liste ? liste.length : 1;
  console.log(niveau + ' ' + message + (liste ? ' : ' + liste.length : ''));
  for (const x of (liste || []).slice(0, 100)) console.log('    ' + String(x).replace(/\s+/g, ' ').slice(0, 160));
  if (liste && liste.length > 100) console.log('    ... et ' + (liste.length - 100) + ' autres');
}
function fenetre(...fichiers) {
  const window = {}, contexte = vm.createContext({ window });
  for (const f of fichiers) vm.runInContext(lire(f), contexte, { filename: f });
  return window;
}
const pages = d => fs.readdirSync(path.join(RACINE, d)).filter(f => f.endsWith('.html')).map(f => f.slice(0, -5));
function types(noeud, trouves = []) {
  if (Array.isArray(noeud)) noeud.forEach(x => types(x, trouves));
  else if (noeud && typeof noeud === 'object') {
    if (typeof noeud.type === 'string') trouves.push(noeud.type);
    Object.values(noeud).forEach(x => types(x, trouves));
  }
  return trouves;
}

function fiches() {
  console.log('== Fiches d\'aide');
  const w = fenetre('outils/fiches/fiches-data.js', 'outils/fiches/fiches-data-en.js');
  const donnees = new Map(Object.values(w.FICHES).map(f => [f.t, f])), en = w.FICHES_EN;
  const fr = pages('aide'), an = pages('aide/en');
  const LIBRES = ['vue-reseau'];   // page ecrite a la main, sans donnees
  dire('ERREUR', 'fiche francaise sans version anglaise', fr.filter(t => !an.includes(t)));
  dire('ERREUR', 'fiche anglaise sans version francaise', an.filter(t => !fr.includes(t)));
  dire('ERREUR', 'donnees sans page dans aide/ (a generer)', [...donnees.keys()].filter(t => !fr.includes(t)));
  dire('ERREUR', 'page sans donnees dans fiches-data.js (perdue si on regenere)', fr.filter(t => !donnees.has(t) && !LIBRES.includes(t)));
  dire('ERREUR', 'donnees francaises sans texte anglais', [...donnees.keys()].filter(t => !en[t]));
  dire('ERREUR', 'nombre de points different entre francais et anglais', [...donnees].filter(([t, f]) => en[t] &&
    ['util', 'savoir'].some(k => [].concat(f[k] || []).length !== [].concat(en[t][k] || []).length)).map(([t]) => t));
  const exemple = (d, t) => {
    const m = lire(d + '/' + t + '.html').match(/<script type="application\/json" id="programme-exemple">([\s\S]*?)<\/script>/);
    return m ? types(JSON.parse(m[1])).join() : null;
  };
  const casses = [], differents = [], liens = [], langue = [];
  for (const [d, liste, lang] of [['aide', fr, 'fr'], ['aide/en', an, 'en']]) for (const t of liste) {
    const html = lire(d + '/' + t + '.html');
    if (!new RegExp('<html[^>]*lang="' + lang).test(html)) langue.push(d + '/' + t);
    try { exemple(d, t); } catch { casses.push(d + '/' + t); }
    for (const [, lien] of html.replace(/<svg[\s\S]*?<\/svg>/g, '').matchAll(/(?:src|href)="([^"#]+)"/g))
      if (!/^(https?:|data:|mailto:|javascript:)/.test(lien) && !fs.existsSync(path.join(RACINE, d, decodeURIComponent(lien.split(/[?#]/)[0])))) liens.push(d + '/' + t + ' -> ' + lien);
  }
  for (const t of fr.filter(x => an.includes(x))) try { if (exemple('aide', t) !== exemple('aide/en', t)) differents.push(t); } catch { /* deja signale */ }
  // Page perimee : texte absent de la page (donnees changees sans regenerer), ou ancien libelle dans le dessin.
  const nu = s => String(s).replace(/<[^>]*>/g, '').replace(/\*\*/g, '').replace(/&amp;/g, '&').replace(/&lt;/g, '<').replace(/&gt;/g, '>').replace(/&quot;/g, '"').replace(/&#39;/g, '\'').replace(/\s+/g, ' ').trim();
  const textePerime = [], dessinPerime = [];
  for (const [d, liste, source, libelle] of [['aide', fr, t => donnees.get(t), 'matrice LED : afficher'], ['aide/en', an, t => en[t], 'LED matrix: show']]) for (const t of liste) {
    const f = source(t); if (!f) continue;
    const html = lire(d + '/' + t + '.html'), page = nu(html.replace(/<svg[\s\S]*?<\/svg>/g, ''));
    if (['titre', 'sert', 'util', 'savoir', 'legende'].some(k => [].concat(f[k] || []).some(s => !page.includes(String(s).replace(/\*\*/g, '').replace(/\s+/g, ' ').trim())))) textePerime.push(d + '/' + t);
    let ex = ''; try { ex = exemple(d, t) || ''; } catch { /* deja signale */ }
    const dessins = nu((html.match(/<text[^>]*>[\s\S]*?<\/text>/g) || []).join(' '));
    if (ex.split(',').includes('afficher_valeur') && !dessins.includes(libelle)) dessinPerime.push(d + '/' + t);
  }
  dire('ERREUR', 'texte de la page different des donnees (a regenerer)', textePerime);
  dire('ERREUR', 'dessin de l\'exemple perime, ancien libelle de « matrice LED : afficher » (a regenerer)', dessinPerime);
  dire('ERREUR', 'programme d\'exemple illisible', casses);
  dire('ERREUR', 'blocs de l\'exemple differents entre francais et anglais', differents);
  dire('ERREUR', 'image ou lien introuvable', liens);
  dire('ERREUR', 'langue de la page incorrecte', langue);
  const menu = [...new Set([...lire('un.js').matchAll(/kind['"]?\s*:\s*['"]block['"]\s*,\s*['"]?type['"]?\s*:\s*['"]([^'"]+)['"]/gi)].map(m => m[1]))];
  dire('A VOIR', 'bloc du menu sans fiche', menu.filter(t => !fr.includes(t)));
  console.log(fr.length + ' fiches francaises, ' + an.length + ' anglaises, ' + menu.length + ' blocs de menu releves.');
}

const texteConsigne = c => String(c || '').split('\n\n')[0];   // la suite est un code, jamais traduit
function traduction() {
  console.log('== Traduction anglaise');
  const D = fenetre('langue-en.js', 'langue-cycle4-en.js').DICO_EN;
  const serre = s => String(s).replace(/\s+/g, ' ').trim();
  const cles = new Set(Object.keys(D).map(serre)), absent = s => s && /\p{L}/u.test(s) && !cles.has(serre(s));
  const banque = JSON.parse(lire('exercices.json')), manque = [];
  for (const n of banque.niveaux) {
    for (const s of [n.titre, n.notion]) if (absent(s)) manque.push(n.id + ' ' + s);
    for (const e of n.exercices) for (const s of [e.titre, texteConsigne(e.consigne), ...(e.indices || [])]) if (absent(s)) manque.push(e.id + ' ' + s);
  }
  dire('ERREUR', 'texte d\'exercice sans traduction', manque.filter(s => !/^k\d Kitronik — \S+:bit$/.test(s)));   // noms de produits
  const exemples = [...lire('en-classe.js').matchAll(/(?:titre|aide): '((?:[^'\\]|\\.)*)'/g)].map(m => m[1].replace(/\\'/g, '\''));
  dire('ERREUR', 'programme exemple sans traduction', exemples.filter(absent));
  const reperes = s => (s.match(/\{\w+\}/g) || []).sort().join();
  dire('ERREUR', 'reperes {x} differents', Object.entries(D).filter(([k, v]) => !k.startsWith('html:') && reperes(k) !== reperes(v)).map(x => x[0]));
  dire('ERREUR', 'traduction vide', Object.entries(D).filter(([, v]) => typeof v !== 'string' || !v.trim()).map(x => x[0]));
  const doubles = [];
  for (const f of ['langue-en.js', 'langue-cycle4-en.js']) {
    const vus = new Map();
    for (const m of lire(f).matchAll(/^\s*("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')\s*:\s*("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')/gm)) {
      const k = vm.runInNewContext(m[1]), v = vm.runInNewContext(m[2]);
      if (vus.has(k)) doubles.push((vus.get(k) === v ? 'identique ' : 'DIFFERENTE ') + f + ' ' + k);
      vus.set(k, v);
    }
  }
  dire('ERREUR', 'cle en double, traductions differentes', doubles.filter(x => x.startsWith('DIFF')));
  dire('A VOIR', 'cle en double, meme traduction', doubles.filter(x => x.startsWith('ident')));
  const page = lire('index.html').replace(/<!--[\s\S]*?-->/g, '').replace(/<(script|style|svg)[\s\S]*?<\/\1>/g, '');
  const attributs = [...page.matchAll(/\s(?:title|placeholder|aria-label)="([^"]+)"/g)].map(m => m[1].replace(/&amp;/g, '&').replace(/&quot;/g, '"').replace(/&#39;/g, '\''));
  dire('A VOIR', 'bulle ou libelle de index.html sans traduction', [...new Set(attributs.filter(absent))]);
  dire('A VOIR', 'orthographe americaine', Object.entries(D).filter(([, v]) => /\b(colou?rs?|center|gray|analog|meter)\b/i.test(v) && !/\b(colours?)\b/i.test(v)).map(([k, v]) => v));
  console.log(Object.keys(D).length + ' entrees.');
}

function exercices() {
  console.log('== Module exercices');
  const banque = JSON.parse(lire('exercices.json')), tous = banque.niveaux.flatMap(n => n.exercices.map(e => ({ n, e })));
  const ids = tous.map(x => x.e.id), idsNiveaux = banque.niveaux.map(n => n.id);
  dire('ERREUR', 'identifiant en double', [...ids, ...idsNiveaux].filter((x, i, l) => l.indexOf(x) !== i));
  let anciens = null;
  try { anciens = JSON.parse(execFileSync('git', ['show', 'HEAD:exercices.json'], { cwd: RACINE, encoding: 'utf8', maxBuffer: 5e7 })); } catch { dire('A VOIR', 'pas de version Git pour comparer les identifiants'); }
  if (anciens) dire('ERREUR', 'identifiant disparu depuis le dernier commit (progression des eleves perdue)', anciens.niveaux.flatMap(n => n.exercices.map(e => e.id)).filter(i => !ids.includes(i)));
  const sans = (f, m, niveau = 'ERREUR') => dire(niveau, m, tous.filter(f).map(x => x.e.id));
  sans(({ e }) => !e.titre || !e.consigne, 'titre ou consigne absent');
  sans(({ e }) => (e.indices || []).length !== 3, 'nombre d\'indices different de 3');
  sans(({ e }) => !e.regle && !(e.cycle4 && e.cycle4.validation === 'enseignant'), 'ni regle, ni correction enseignant');
  // Validation « comportement » sans solution : normal quand il suffit d'agir dans la vue Reseau (R5.3, un ping).
  const sansSolution = ({ e }) => e.regle && !e.solution && !e.solution_reseau, agir = ({ e }) => !!e.cycle4 && e.cycle4.validation === 'comportement';
  sans(x => sansSolution(x) && !agir(x), 'regle sans solution');
  sans(x => sansSolution(x) && agir(x), 'comportement a realiser, sans solution', 'A VOIR');
  sans(({ e }) => !e.cycle4 || ['classe', 'reference', 'objectif', 'besoin', 'analyse', 'protocole', 'critere', 'validation'].some(k => !e.cycle4[k]), 'fiche cycle4 incomplete');
  sans(({ e }) => e.cycle4 && !['structure', 'comportement', 'enseignant'].includes(e.cycle4.validation), 'validation inconnue');
  const objectifs = new Set(JSON.stringify(banque.referentiel_competences).match(/"id":\s*"[^"]+"/g).map(s => s.split('"')[3]));
  sans(({ e }) => !(e.competences || []).length || e.competences.some(c => !objectifs.has(c)), 'competence absente ou inconnue');
  dire('ERREUR', 'niveau sans classe', banque.niveaux.filter(n => !n.classe).map(n => n.id));
  dire('ERREUR', '« apres » vise un exercice absent', banque.niveaux.filter(n => n.apres && !ids.includes(n.apres)).map(n => n.id));
  dire('ERREUR', 'programme exemple (en-classe.js) sans exercice', [...lire('en-classe.js').matchAll(/exercice: '([^']+)'/g)].map(m => m[1]).filter(i => !ids.includes(i)));
  console.log(tous.length + ' exercices, ' + banque.niveaux.length + ' niveaux. Solutions et departs : a verifier dans l\'editeur (agent module-exercices).');
}

function miroir() {
  console.log('== Miroir site_web');
  const site = path.join(RACINE, 'site_web'), differents = [], absents = [];
  const parcourir = d => { for (const x of fs.readdirSync(d, { withFileTypes: true })) {
    const p = path.join(d, x.name), r = path.relative(site, p);
    if (x.isDirectory()) { parcourir(p); continue; }
    if (r === '.nojekyll') continue;
    const s = path.join(RACINE, r);
    if (!fs.existsSync(s)) absents.push(r); else if (!fs.readFileSync(p).equals(fs.readFileSync(s))) differents.push(r);
  } };
  parcourir(site);
  dire('ERREUR', 'fichier different de la racine', differents);
  dire('A VOIR', 'fichier absent de la racine', absents);
  const scripts = [...lire('index.html').matchAll(/<script[^>]*\ssrc="([^":?]+)"/g)].map(m => m[1]);
  const manquants = [];
  const aide = d => { for (const x of fs.readdirSync(path.join(RACINE, d), { withFileTypes: true })) x.isDirectory() ? aide(d + '/' + x.name) : fs.existsSync(path.join(site, d, x.name)) || manquants.push(d + '/' + x.name); };
  aide('aide');
  dire('ERREUR', 'fichier necessaire absent de site_web', [...scripts.filter(f => !fs.existsSync(path.join(site, f))), ...manquants]);
}

const TOUT = { fiches, traduction, exercices, miroir }, choix = process.argv.slice(2);
for (const c of choix) if (!TOUT[c]) { console.error('Controle inconnu : ' + c + ' (' + Object.keys(TOUT).join(', ') + ')'); process.exit(2); }
for (const c of choix.length ? choix : Object.keys(TOUT)) TOUT[c]();
console.log(erreurs ? '\nRESULTAT : ' + erreurs + ' erreur(s)' : '\nRESULTAT : aucune erreur');
process.exit(erreurs ? 1 : 0);
