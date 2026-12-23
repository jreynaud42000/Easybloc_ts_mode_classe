import importlib.util
import json
import subprocess
import unittest
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
CLES_CYCLE4 = {"classe", "reference", "objectif", "besoin", "analyse", "protocole", "critere", "validation"}
CLES_COMPORTEMENT = {"ping_envoye", "web_envoye", "ts_recu", "mqtt_publie", "mqtt_remis"}
IDS_COMPORTEMENT = {"R5.3", "R5.5", "R4.4", "R4.5", "R3.2", "R3.3", "R3.4", "R3.5"}


def charger(chemin):
    return json.loads(chemin.read_text(encoding="utf-8"))


def exercices_par_id(data):
    return {e["id"]: (n, e) for n in data["niveaux"] for e in n.get("exercices", [])}


def contient_cle(node, clés):
    if isinstance(node, dict):
        return bool(clés.intersection(node)) or any(contient_cle(v, clés) for v in node.values())
    if isinstance(node, list):
        return any(contient_cle(v, clés) for v in node)
    return False


def types_blocs(node):
    trouves = set()
    if isinstance(node, dict):
        if isinstance(node.get("type"), str):
            trouves.add(node["type"])
        for valeur in node.values():
            trouves.update(types_blocs(valeur))
    elif isinstance(node, list):
        for valeur in node:
            trouves.update(types_blocs(valeur))
    return trouves


class TestContenuCycle4(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = charger(RACINE / "exercices.json")
        cls.par_id = exercices_par_id(cls.data)
        cls.niveaux = {n["id"]: n for n in cls.data["niveaux"]}
        original = subprocess.run(
            # Dernier commit avant le cycle 4 (126 exercices) : reference fixe, HEAD contient deja les nouveaux.
            ["git", "show", "f80d572:exercices.json"], cwd=RACINE,
            check=True, capture_output=True, text=True, encoding="utf-8",
        ).stdout
        cls.anciens_ids = set(exercices_par_id(json.loads(original)))

    def test_identifiants_conserves_et_nouvelles_activites(self):
        ids = list(self.par_id)
        self.assertEqual(len(ids), len(set(ids)), "Identifiants d’exercices dupliqués")
        self.assertTrue(self.anciens_ids.issubset(ids), "Des anciens exercices ont été perdus")
        self.assertEqual(len(self.anciens_ids), 126)
        self.assertEqual(set(ids) - self.anciens_ids, {f"C4.{i}" for i in range(1, 9)})
        self.assertEqual(len(ids), 134)

    def test_referentiel_et_metadonnees_complets(self):
        referentiel = self.data.get("referentiel_cycle4", {})
        self.assertIn("2025", json.dumps(referentiel, ensure_ascii=False))
        self.assertIn("projet", json.dumps(referentiel, ensure_ascii=False).lower())
        for identifiant, (_, exercice) in self.par_id.items():
            with self.subTest(exercice=identifiant):
                cycle4 = exercice.get("cycle4", {})
                self.assertEqual(set(cycle4), CLES_CYCLE4)
                for clé in CLES_CYCLE4:
                    self.assertIsInstance(cycle4[clé], str)
                    self.assertTrue(cycle4[clé].strip(), f"{clé} vide")
                self.assertIn(cycle4["classe"], {"5e", "4e", "3e"})
                self.assertIn(cycle4["validation"], {"structure", "comportement", "enseignant"})
                self.assertIn("PDF", cycle4["reference"])

    def test_referentiel_competences_et_liens(self):
        referentiel = self.data.get("referentiel_competences", {})
        groupes = referentiel.get("competences", [])
        self.assertEqual(len(groupes), 7)
        objectifs = [objectif for groupe in groupes for objectif in groupe.get("objectifs", [])]
        self.assertEqual(len(objectifs), 32)
        ids_objectifs = [objectif["id"] for objectif in objectifs]
        self.assertEqual(len(ids_objectifs), len(set(ids_objectifs)), "Identifiants d’objectifs dupliqués")
        for groupe in groupes:
            self.assertTrue(groupe["id"] and groupe["titre"] and groupe["reference"])
            for objectif in groupe["objectifs"]:
                self.assertTrue(objectif["titre"] and objectif["reference"])
                self.assertTrue(objectif["classes"])
        utilises = set()
        for identifiant, (_, exercice) in self.par_id.items():
            with self.subTest(exercice=identifiant):
                tags = exercice.get("competences")
                self.assertIsInstance(tags, list)
                self.assertTrue(tags, "Exercice sans compétence")
                self.assertEqual(len(tags), len(set(tags)), "Compétence dupliquée")
                self.assertTrue(set(tags).issubset(ids_objectifs), "Compétence inconnue")
                utilises.update(tags)
        self.assertEqual(utilises, set(ids_objectifs), "Objectif sans exercice")
        self.assertIn("programmation.logique", self.par_id["B.5"][1]["competences"])
        self.assertIn("chaines.information", self.par_id["C4.3"][1]["competences"])
        self.assertIn("programmation.evenement", self.par_id["C4.3"][1]["competences"])

    def test_validation_distinguée_du_comportement(self):
        comportement = set()
        for identifiant, (_, exercice) in self.par_id.items():
            validation = exercice["cycle4"]["validation"]
            regle = exercice.get("regle")
            if validation == "comportement":
                comportement.add(identifiant)
                self.assertTrue(contient_cle(regle, CLES_COMPORTEMENT), identifiant)
            if validation == "structure":
                self.assertTrue(regle, identifiant)
                self.assertFalse(contient_cle(regle, CLES_COMPORTEMENT), identifiant)
            if not regle:
                self.assertEqual(validation, "enseignant", identifiant)
        self.assertEqual(comportement, IDS_COMPORTEMENT)

    def test_progressivite_et_deplacements(self):
        presences = {niveau: {e["id"] for e in n.get("exercices", [])} for niveau, n in self.niveaux.items()}
        self.assertTrue({"4.1", "4.3", "4.4", "5.3", "5.4"}.issubset(presences["n3"]))
        self.assertEqual(presences["n4"], {"4.2", "4.5"})
        self.assertEqual(presences["n5"], {"5.1", "5.2"})
        self.assertIn("5.5", presences["sB"])
        self.assertIn("A.4", presences["sB"])
        self.assertIn("5.6", presences["n8"])
        self.assertNotIn("8.2", presences["n8"])
        self.assertEqual(self.niveaux["sC"]["exercices"][0]["id"], "8.2")
        self.assertEqual(presences["R5"], {"R5.1", "R5.3"})
        self.assertTrue({"R5.2", "R5.5"}.issubset(presences["R4"]))
        self.assertIn("R5.4", presences["R3"])
        self.assertEqual(self.par_id["B.1"][1]["cycle4"]["classe"], "5e")
        for identifiant in ["B.2", "B.3", "B.4", "B.5", "B.6", "A.4", "5.5", "8.2"]:
            attendu = "3e" if identifiant == "8.2" else "4e"
            self.assertEqual(self.par_id[identifiant][1]["cycle4"]["classe"], attendu, identifiant)

    def test_feu_orange_trois_secondes(self):
        for identifiant in ["K1.2", "K1.3"]:
            exercice = self.par_id[identifiant][1]
            textes = " ".join([exercice.get("consigne", "")] + exercice.get("indices", []))
            self.assertNotRegex(textes, r"orange[^\n]{0,40}1 seconde")
            solution = json.dumps(exercice.get("solution", {}), ensure_ascii=False)
            self.assertNotIn('"NUM": 1', solution, identifiant)
        self.assertIn("orange pendant 3 secondes", self.par_id["K1.2"][1]["consigne"])

    def test_anomalies_ponctuelles_corrigees(self):
        self.assertNotIn("engrenages", self.niveaux["ts2"].get("notion", "").lower())
        r32 = self.par_id["R3.2"][1]
        self.assertEqual(r32["depart_reseau"], r32["solution_reseau"])
        self.assertIn("ping_envoye", r32["regle"]["reseau"])   # sinon validé dès l'ouverture
        self.assertIn("C4.7", r32["consigne"])
        r35 = self.par_id["R3.5"][1]
        self.assertEqual(set(r35["solutions_par_carte"]), {"Carte 1", "Carte 2"})
        self.assertIn("iotbit_publier", types_blocs(r35["solutions_par_carte"]["Carte 1"]))
        types_carte2 = types_blocs(r35["solutions_par_carte"]["Carte 2"])
        self.assertIn("iotbit_abonner", types_carte2)
        self.assertIn("iotbit_message", types_carte2)

    def test_nouvelles_activites_et_ressources(self):
        c4 = self.niveaux["c4"]
        self.assertTrue(c4.get("independant"))
        self.assertEqual([e["id"] for e in c4["exercices"]], [f"C4.{i}" for i in range(1, 9)])
        for exercice in c4["exercices"]:
            self.assertEqual(exercice["cycle4"]["validation"], "enseignant")
            self.assertNotIn("regle", exercice)
            self.assertGreaterEqual(len(exercice.get("indices", [])), 2)
        csv = RACINE / "donnees" / "temperature_supervision.csv"
        self.assertTrue(csv.is_file())
        self.assertGreaterEqual(len(csv.read_text(encoding="utf-8").splitlines()), 21)
        for nom, terme in [("routage_cycle4.html", "routage"), ("chiffrement_cycle4.html", "chiffrement")]:
            fiche = RACINE / "aide" / "reseau" / nom
            self.assertTrue(fiche.is_file())
            self.assertIn(terme, fiche.read_text(encoding="utf-8").lower())
        spec = (RACINE / "app.spec").read_text(encoding="utf-8")
        self.assertIn("donnees/temperature_supervision.csv", spec)
        self.assertIn("langue-cycle4-en.js", spec)
        self.assertIn("competences.js", spec)
        index = (RACINE / "index.html").read_text(encoding="utf-8")
        self.assertIn('<script src="langue-cycle4-en.js"></script>', index)
        self.assertIn('<script src="competences.js"></script>', index)

    def test_traductions_des_textes_modifies(self):
        dictionnaire = ((RACINE / "langue-en.js").read_text(encoding="utf-8") + "\n" +
                        (RACINE / "langue-cycle4-en.js").read_text(encoding="utf-8"))
        identifiants = ["K1.2", "K1.3", "C.3", "C.4", "R3.2"] + [f"C4.{i}" for i in range(1, 9)]
        for identifiant in identifiants:
            exercice = self.par_id[identifiant][1]
            textes = [exercice["consigne"].split("\n\n")[0], exercice["titre"]] + exercice.get("indices", [])
            for texte in textes:
                with self.subTest(exercice=identifiant, texte=texte[:60]):
                    self.assertIn(json.dumps(texte, ensure_ascii=False), dictionnaire)
        for texte in [self.niveaux["c4"]["titre"], self.niveaux["c4"]["notion"],
                      self.niveaux["n3"]["titre"], self.niveaux["n4"]["titre"],
                      self.niveaux["n5"]["titre"], self.niveaux["ts2"]["notion"]]:
            self.assertIn(json.dumps(texte, ensure_ascii=False), dictionnaire)
        self.assertNotIn("Diagramping", dictionnaire)

    def test_traductions_des_filtres_competences(self):
        dictionnaire = (RACINE / "langue-cycle4-en.js").read_text(encoding="utf-8")
        for texte in [
            "Filtrer par compétences cycle 4", "Effacer les filtres", "Tout sélectionner",
            "Tout désélectionner", "Aucun exercice ne correspond aux compétences cochées.",
            "Exercices correspondant à au moins une compétence cochée.",
        ]:
            with self.subTest(texte=texte):
                self.assertIn(json.dumps(texte, ensure_ascii=False), dictionnaire)

    def test_sanitisation_des_nouvelles_solutions(self):
        spec = importlib.util.spec_from_file_location("classe_test", RACINE / "classe.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        seance = {"mode": "eval", "exercices": [{
            "id": "X", "solution": {}, "solution_reseau": {}, "solutions_par_carte": {},
            "indices": ["secret"], "cycle4": {"objectif": "public"},
        }]}
        resultat = module.seance_pour_eleves(seance)["exercices"][0]
        for clé in ["solution", "solution_reseau", "solutions_par_carte", "indices"]:
            self.assertNotIn(clé, resultat)
        self.assertIn("cycle4", resultat)

    def test_site_web_synchronise(self):
        relatifs = [
            "exercices.json", "exercices.js", "seances.js", "competences.js", "index.html", "readme.txt", "langue-cycle4-en.js",
            "donnees/temperature_supervision.csv",
            "aide/reseau/routage_cycle4.html", "aide/reseau/chiffrement_cycle4.html",
        ]
        for relatif in relatifs:
            with self.subTest(fichier=relatif):
                source = RACINE / relatif
                copie = RACINE / "site_web" / relatif
                self.assertTrue(copie.is_file(), f"Copie absente : {relatif}")
                self.assertEqual(source.read_bytes(), copie.read_bytes(), relatif)

    def test_script_synchronisation(self):
        resultat = subprocess.run(
            ["python", "outils/synchroniser_site_web.py", "--check"],
            cwd=RACINE, capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(resultat.returncode, 0, resultat.stdout + resultat.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
