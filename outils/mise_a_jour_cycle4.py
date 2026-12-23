"""Migration idempotente de la banque d'exercices vers le référentiel cycle 4.

Document de référence : projet d'aménagement des programmes de technologie du cycle 4,
juin 2025 (document de travail non engageant, voir page 1 du PDF).

Usage : python outils/mise_a_jour_cycle4.py
Le script préserve les IDs des exercices et peut être relancé sans duplication.
"""

import copy
import json
import re
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
FICHIER = RACINE / "exercices.json"
CHAMPS = ["classe", "reference", "objectif", "besoin", "analyse", "protocole", "critere", "validation"]
CLES_COMPORTEMENT = {"ping_envoye", "web_envoye", "ts_recu", "mqtt_publie", "mqtt_remis"}


def C(classe, reference, objectif, besoin, analyse, protocole, critere):
    return {
        "classe": classe, "reference": reference, "objectif": objectif, "besoin": besoin,
        "analyse": analyse, "protocole": protocole, "critere": critere,
    }


DEFAUTS = {
    "n1": C("5e", "PDF p. 39, 58", "Réaliser une séquence simple de sorties sur un OST.",
            "Afficher une information sur la matrice de la micro:bit.",
            "Identifier la sortie, les instructions et leur ordre d’exécution.",
            "Lancer le programme dans le simulateur puis sur la carte et comparer l’affichage attendu.",
            "L’affichage observé correspond à la consigne et son fonctionnement est expliqué en langage naturel."),
    "n2": C("5e", "PDF p. 39, 58", "Utiliser des instructions itératives et leurs paramètres.",
            "Répéter une action pendant une durée ou un nombre de tours déterminé.",
            "Repérer la boucle, son corps et les paramètres de durée ou de répétition.",
            "Modifier une durée ou un nombre d’itérations, puis observer le programme en pas à pas.",
            "Le nombre de répétitions et la temporisation observés correspondent aux paramètres choisis."),
    "n4": C("5e", "PDF p. 39, 58", "Programmer une instruction conditionnelle à partir d’une entrée.",
            "Faire réagir la carte à un bouton ou à une grandeur physique.",
            "Identifier l’entrée, la condition, les deux branches et la sortie de l’OST.",
            "Tester la condition vraie puis fausse en faisant varier le bouton ou la grandeur mesurée.",
            "Chaque branche produit la sortie attendue et le traitement de la donnée est expliqué."),
    "n5": C("5e", "PDF p. 31, 39", "Acquérir une grandeur physique et utiliser la donnée produite.",
            "Mesurer une température ou une inclinaison avec les capteurs de la carte.",
            "Associer le capteur, la donnée acquise, son format et son utilisation dans le programme.",
            "Faire varier la grandeur, relever plusieurs valeurs et comparer les affichages obtenus.",
            "Les mesures évoluent avec la grandeur et la donnée affichée est correctement interprétée."),
    "n3": C("4e", "PDF p. 40, 58-59", "Déclencher une séquence d’instructions par un événement.",
            "Faire interagir un utilisateur ou une autre carte avec l’OST.",
            "Identifier l’événement, la séquence déclenchée et les entrées/sorties associées.",
            "Déclencher chaque événement séparément puis tester un événement non prévu.",
            "Seul l’événement attendu déclenche la séquence et son enchaînement est décrit."),
    "n6": C("4e", "PDF p. 31-32, 45", "Associer les constituants d’une chaîne d’information à leur fonction.",
            "Ajouter un module Grove pour acquérir une grandeur ou produire une action.",
            "Schématiser capteur ou IHM, traitement, actionneur et liaisons de l’OST.",
            "Faire varier l’entrée du module et tester la commande de la sortie sur la maquette.",
            "La chaîne est correctement nommée et le comportement observé valide son fonctionnement."),
    "n7": C("4e", "PDF p. 27-28, 45", "Commander un actionneur dans la chaîne d’énergie d’un OST.",
            "Motoriser un modèle ou produire un mouvement avec une carte d’extension.",
            "Identifier commander, convertir et transmettre dans la chaîne d’énergie.",
            "Tester les commandes et les arrêts en sécurité en observant le mouvement réel ou simulé.",
            "L’actionneur répond à la commande et les fonctions de la chaîne sont correctement associées."),
    "n8": C("4e", "PDF p. 32-33, 40", "Structurer et exploiter des données produites par un OST.",
            "Utiliser une liste ou des mesures de supervision pour comprendre un comportement.",
            "Identifier les formats, les données d’entrée, les transformations et les données produites.",
            "Filtrer, trier ou parcourir les données puis décrire le comportement obtenu en langage naturel.",
            "La structure de données est adaptée et l’exploitation permet d’expliquer le comportement de l’OST."),
    "sA": C("5e", "PDF p. 39, 57-58", "Analyser un programme fourni et modifier ses paramètres.",
            "Adapter le comportement d’un OST existant à un nouveau besoin simple.",
            "Repérer les entrées/sorties et anticiper l’effet du paramètre à modifier.",
            "Tester l’avant/après en simulation pas à pas puis sur l’OST et comparer les comportements.",
            "La modification produit l’effet prévu et son influence sur la fonctionnalité est expliquée."),
    "sB": C("4e", "PDF p. 40, 58-59", "Combiner événements, variables et opérateurs logiques.",
            "Prendre une décision à partir de plusieurs conditions ou actions utilisateur.",
            "Écrire l’algorithme des combinaisons de conditions et des données utilisées.",
            "Tester toutes les combinaisons vraie/fausse et chaque événement dans le simulateur ou sur l’OST.",
            "Chaque combinaison produit la sortie prévue par l’algorithme."),
    "sC": C("3e", "PDF p. 40, 57-59", "Structurer un programme avec des fonctions et relier blocs et Python.",
            "Décomposer la commande d’un OST en sous-objectifs et un programme principal.",
            "Écrire les algorithmes des sous-objectifs puis leur traduction en fonctions et en Python.",
            "Tester chaque fonction en pas à pas, puis le programme principal sur l’OST ; comparer les deux langages.",
            "Les fonctions sont testées séparément et le programme principal produit le comportement attendu."),
    "sD": C("3e", "PDF p. 59", "Entraîner, tester et intégrer un modèle d’IA de classification.",
            "Utiliser une classification pour commander une fonctionnalité de la micro:bit.",
            "Sélectionner les données, définir les classes et rechercher les biais du jeu d’exemples.",
            "Entraîner le modèle, le tester avec des exemples nouveaux puis l’intégrer à l’OST ; aucune image n’est enregistrée.",
            "Le modèle commande l’OST et les limites ou biais observés débouchent sur une correction du jeu de données."),
    "n9": C("4e", "PDF p. 23-24, 27, 57-59", "Programmer et valider les chaînes d’information et d’énergie d’un robot.",
            "Déplacer le Maqueen Plus et lui faire éviter un obstacle.",
            "Associer capteurs, traitement, moteurs et algorithme de déplacement.",
            "Tester les capteurs et les déplacements, puis mesurer une distance ou un temps de réaction à comparer à une exigence.",
            "Le comportement du robot et la mesure obtenue permettent de conclure sur l’exigence."),
    "n10": C("4e", "PDF p. 23-24, 27, 57-59", "Programmer et valider les capteurs et actionneurs du Maqueen Lite.",
            "Faire patrouiller ou stationner le robot selon son environnement.",
            "Identifier les capteurs, les actionneurs et l’algorithme de décision.",
            "Tester les seuils et les déplacements puis comparer une performance mesurée à l’exigence.",
            "Les états des capteurs et les actions du robot correspondent au comportement attendu."),
    "n11": C("4e", "PDF p. 23-24, 27, 57-59", "Programmer et valider un robot mobile et ses capteurs.",
            "Faire se déplacer le Kitrobot et réagir à une ligne ou à un obstacle.",
            "Décrire les chaînes d’information et d’énergie ainsi que l’algorithme de conduite.",
            "Tester les trajectoires et les détections, puis comparer le résultat à un critère de performance.",
            "La trajectoire et les réactions observées satisfont le critère ou permettent d’identifier l’écart."),
    "n12": C("4e", "PDF p. 23-24, 31-32", "Exploiter les données d’un capteur de distance dans un OST.",
            "Mesurer les distances et choisir une direction d’évitement avec le LiDAR.",
            "Associer grandeur analogique, acquisition, format de données et décision du programme.",
            "Comparer plusieurs distances mesurées à une référence puis tester les directions sur le robot.",
            "Les données sont correctement interprétées et la conduite respecte le critère de distance choisi."),
    "k1": C("5e", "PDF p. 20, 39, 58", "Programmer les états et les temporisations d’un feu tricolore.",
            "Commander un feu et prendre en compte l’interaction d’un piéton.",
            "Décrire les états, les transitions, les durées et l’événement piéton.",
            "Observer chaque état et mesurer les durées, puis déclencher le bouton piéton.",
            "La séquence et les durées observées correspondent à la consigne et aux exigences de sécurité définies."),
    "k2": C("5e", "PDF p. 23-24, 31", "Automatiser un éclairage à partir d’une grandeur lumineuse.",
            "Allumer un lampadaire lorsque la luminosité devient insuffisante.",
            "Identifier le capteur, le seuil de décision et l’actionneur de la chaîne d’information.",
            "Relever les valeurs jour/nuit et tester le seuil en le comparant à une exigence définie.",
            "La lampe commute dans le bon sens et le seuil choisi est justifié par des mesures."),
    "k3": C("5e", "PDF p. 20, 27, 31", "Commander une barrière en intégrant une contrainte de sécurité.",
            "Contrôler l’accès à un parking et prévenir les utilisateurs.",
            "Identifier l’IHM, l’actionneur, la temporisation et le dispositif d’avertissement.",
            "Tester ouverture, fermeture, temporisation et signal sonore dans des situations normales et limites.",
            "La barrière et l’avertissement fonctionnent dans l’ordre prévu sans situation dangereuse non traitée."),
    "k4": C("4e", "PDF p. 20, 27, 41-42", "Coordonner plusieurs actionneurs dans un système de sécurité.",
            "Gérer le passage d’un train et celui des voitures sur un passage à niveau.",
            "Écrire l’algorithme des états et analyser les interactions entre feu, sonnerie et barrière.",
            "Simuler l’arrivée puis le départ du train et vérifier chaque transition et temporisation.",
            "Les états successifs respectent la séquence de sécurité définie et sont expliqués."),
    "ts1": C("5e", "PDF p. 20, 31, 57-58", "Automatiser une pergola à partir de capteurs environnementaux.",
            "Protéger l’espace de la pluie et commander lames et éclairage.",
            "Décrire la chaîne d’information et les interactions entre pluie, eau, lames et LED.",
            "Créer les événements pluie et sec, puis valider les réactions et le niveau d’eau affiché.",
            "Les actionneurs réagissent aux événements et la chaîne d’information est correctement décrite."),
    "ts2": C("4e", "PDF p. 20, 26-28, 36-38", "Commander, sécuriser et dépanner un portail automatisé.",
            "Ouvrir et fermer le portail sans danger et rétablir une commande inversée.",
            "Analyser la transmission, l’IHM, la temporisation et la relation effet-cause de la panne.",
            "Tester la rampe de mouvement, les boutons et le scénario de panne puis valider la réparation.",
            "Le mouvement est sûr, la panne est expliquée et le comportement réparé est validé par un test."),
    "R5": C("5e", "PDF p. 34", "Identifier les composants et le chemin de l’information dans un réseau local.",
            "Relier des terminaux et suivre un échange dans le réseau de la classe.",
            "Représenter la topologie et identifier terminaux, commutateur, liaisons et chemin du paquet.",
            "Envoyer un ping en simulation et observer les liens aller et retour ainsi que le journal.",
            "Le chemin et le rôle de chaque composant sont correctement identifiés."),
    "R4": C("4e", "PDF p. 35, 53", "Paramétrer et dépanner la communication d’un OST sur un réseau local.",
            "Adresser un objet connecté et lui faire publier ou recevoir un message.",
            "Analyser les adresses, le masque, les sujets MQTT et le chemin des données.",
            "Tester la connexion puis la publication et la réception d’un message dans la simulation.",
            "Les paramètres IP sont cohérents et le message attendu est effectivement reçu."),
    "R3": C("3e", "PDF p. 34-35, 54", "Expliquer le routage et interfacer deux OST à travers plusieurs réseaux.",
            "Faire communiquer des objets et des serveurs situés dans des réseaux différents.",
            "Analyser passerelle, tables de routage, serveurs et confidentialité des échanges.",
            "Vérifier un aller-retour ping, web ou MQTT et représenter le chemin sur un croquis.",
            "Le trajet aller-retour est justifié et la communication entre les OST est validée."),
}


def O(**kwargs):
    return {k: v for k, v in kwargs.items() if v is not None}


SURCHARGES = {
    "B.1": O(classe="5e", reference="PDF p. 39", objectif="Utiliser les opérateurs arithmétiques sur une grandeur mesurée.",
             protocole="Tester la conversion avec 0 °C puis 100 °C et vérifier 32 °F puis 212 °F.",
             critere="La formule et les deux valeurs de référence sont exactes."),
    "A.6": O(reference="PDF p. 36-38, 58", objectif="Mettre au point un programme fourni en formulant une hypothèse de panne.",
             analyse="Comparer le comportement attendu et observé, puis formuler une relation effet-cause.",
             protocole="Faire varier la lumière autour du seuil 200 et tester l’alarme avant et après correction.",
             critere="L’erreur est identifiée et l’alarme fonctionne aux valeurs de test choisies."),
    "C.3": O(reference="PDF p. 40", objectif="Associer les blocs et le texte Python dans les deux sens.",
             protocole="Reconstruire les blocs, les transcrire en Python puis comparer avec le programme fourni.",
             critere="Les correspondances sont expliquées et les deux versions sont fonctionnellement équivalentes."),
    "C.4": O(reference="PDF p. 40", objectif="Associer une condition et ses branches entre blocs et Python.",
             protocole="Reconstruire les blocs, les transcrire en Python puis comparer chaque ligne et chaque branche.",
             critere="Les correspondances sont expliquées et les deux versions produisent le même comportement."),
    "D.1": O(objectif="Sélectionner des données, entraîner et tester un modèle de classification.",
             protocole="Capturer des exemples variés, entraîner le modèle puis le tester avec des gestes nouveaux non enregistrés.",
             critere="Les classes sont distinguées et les limites du jeu de données sont expliquées."),
    "D.3": O(protocole="Déséquilibrer le jeu de données, tester avec d’autres positions et personnes autorisées, sans enregistrer les images, puis proposer une correction.",
             critere="Un biais est observé, documenté et relié à une modification précise du jeu de données."),
    "9.6": O(classe="3e", reference="PDF p. 23-24, 57-59", objectif="Concevoir l’algorithme et le protocole de validation d’un robot explorateur.",
             protocole="Définir soi-même les tests d’obstacle et mesurer la distance d’arrêt pour la comparer à l’exigence de 20 cm.",
             critere="L’algorithme est personnel, les mesures sont consignées et la conclusion compare le résultat à 20 cm."),
    "10.6": O(classe="3e", reference="PDF p. 23-24, 57-59", objectif="Concevoir et valider l’algorithme du robot gardien.",
             protocole="Définir les scénarios d’obstacle et mesurer la distance de déclenchement pour la comparer à 15 cm.",
             critere="Les fonctions et le programme principal sont testés et la distance mesurée est comparée à 15 cm."),
    "11.6": O(classe="3e", reference="PDF p. 23-24, 57-59", objectif="Concevoir et valider l’évitement d’obstacle du Kitrobot.",
             protocole="Choisir les essais et mesurer distance de détection et distance d’arrêt avant de conclure.",
             critere="Le protocole personnel et les mesures permettent de valider ou invalider le comportement."),
    "12.6": O(classe="3e", reference="PDF p. 23-24, 57-59", objectif="Concevoir et valider une stratégie d’évitement avec le LiDAR.",
             protocole="Définir les positions d’obstacle, relever les distances et comparer les réactions à l’exigence de 200 mm.",
             critere="Les mesures et les directions choisies permettent de conclure sur la stratégie."),
    "R3.2": O(objectif="Analyser une table de routage fournie puis valider le trajet aller-retour.",
             analyse="Sur la fiche C4.7, expliquer le rôle de chaque route avant d’utiliser la simulation.",
             protocole="Réaliser l’activité débranchée C4.7, puis vérifier dans la simulation le ping et sa réponse avec les tables fournies.",
             critere="Le trajet aller-retour est justifié sur la fiche et confirmé par la simulation."),
    "R3.5": O(objectif="Interfacer deux OST communicants et valider l’échange entre eux.",
             protocole="Démarrer la Carte 2 abonnée puis la Carte 1 publiante et vérifier la remise du message dans le journal.",
             critere="Les deux programmes sont configurés et la réception sur la Carte 2 est observée."),
}

ORDRES_EXERCICES = {
    "n3": ["3.1", "3.2", "3.3", "3.4", "3.5", "3.6", "4.1", "4.3", "4.4", "5.3", "5.4"],
    "sB": ["B.1", "B.2", "B.3", "B.4", "A.4", "B.5", "B.6", "5.5"],
    "sC": ["8.2", "C.1", "C.2", "C.3", "C.4", "C.5", "C.6"],
    "n8": ["8.1", "8.3", "8.4", "5.6"],
    "R4": ["R4.1", "R4.2", "R4.3", "R4.4", "R4.5", "R5.2", "R5.5"],
    "R3": ["R3.1", "R3.2", "R3.3", "R3.4", "R3.5", "R5.4"],
}
ORDRE_NIVEAUX = ["n1", "n2", "n4", "n5", "n3", "n6", "n7", "n8", "sA", "sB", "sC", "sD", "c4",
                 "n9", "n10", "n11", "n12", "k1", "k2", "k3", "k4", "ts1", "ts2", "R5", "R4", "R3"]
DEPLACES = {"4.1", "4.3", "4.4", "5.3", "5.4", "5.5", "5.6", "8.2", "A.4", "R5.2", "R5.4", "R5.5"}


def contient_cle(node, clés):
    if isinstance(node, dict):
        return bool(clés.intersection(node)) or any(contient_cle(v, clés) for v in node.values())
    if isinstance(node, list):
        return any(contient_cle(v, clés) for v in node)
    return False


def validation(exercice):
    if contient_cle(exercice.get("regle"), CLES_COMPORTEMENT):
        return "comportement"
    return "structure" if exercice.get("regle") else "enseignant"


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


def remplacer_textes(node, ancien, nouveau):
    if isinstance(node, dict):
        for clé, valeur in list(node.items()):
            node[clé] = remplacer_textes(valeur, ancien, nouveau)
    elif isinstance(node, list):
        for i, valeur in enumerate(node):
            node[i] = remplacer_textes(valeur, ancien, nouveau)
    elif isinstance(node, str):
        return node.replace(ancien, nouveau)
    return node


def corriger_attente_orange(node):
    if isinstance(node, dict):
        champs = json.dumps(node.get("fields", {}), ensure_ascii=False).lower()
        if str(node.get("type", "")).startswith("stopbit_") and "0, 1, 0" in champs:
            attente = node.get("next", {}).get("block", {})
            if attente.get("type") == "attendre_temps":
                temps = attente.get("inputs", {}).get("TEMPS", {}).get("block", {})
                if temps.get("type") == "math_number":
                    temps.setdefault("fields", {})["NUM"] = 3
        for valeur in node.values():
            corriger_attente_orange(valeur)
    elif isinstance(node, list):
        for valeur in node:
            corriger_attente_orange(valeur)


def activite(identifiant, titre, consigne, indices, cycle4, points=2):
    return {"id": identifiant, "titre": titre, "consigne": consigne, "indices": indices,
            "points": points, "cycle4": dict(cycle4, validation="enseignant")}


def niveau_c4():
    activites = [
        activite("C4.1", "Mesurer la distance d’arrêt du robot",
                 "À partir du programme du Maqueen, définis un protocole pour mesurer sa distance d’arrêt à trois vitesses. Compare chaque mesure à l’exigence de 15 cm et conclus.",
                 ["Choisis trois vitesses, une méthode de mesure et trois essais reproductibles par vitesse.", "Consigne les distances dans un tableau et calcule une valeur représentative.", "Compare la valeur représentative à 15 cm et propose une amélioration."],
                 C("3e", "PDF p. 23-24", "Définir et mettre en œuvre un protocole de mesure de performance.",
                   "Valider la distance d’arrêt d’un robot mobile par rapport à une exigence de sécurité.",
                   "Choisir les grandeurs, les essais et le mode de calcul d’une valeur représentative.",
                   "Réaliser trois essais à trois vitesses avec le même protocole et comparer les résultats à 15 cm.",
                   "Le protocole est reproductible et la conclusion compare explicitement les mesures à 15 cm.")),
        activite("C4.2", "Valider le seuil du lampadaire",
                 "Mesure le seuil de bascule jour/nuit du LAMP:bit en suivant le protocole fourni par l’enseignant, avec un instrument de mesure que tu choisis. Compare le résultat à l’exigence fournie.",
                 ["Définis ce que signifie « jour » et « nuit » avec une exigence mesurable.", "Répète les mesures en faisant varier lentement la lumière.", "Compare le seuil observé à l’exigence et conclus."],
                 C("4e", "PDF p. 23-24", "Choisir les appareils et mesurer une performance à partir d’un protocole donné.",
                   "Valider la précision de commutation d’un éclairage intelligent.",
                   "Définir la grandeur, l’instrument, les essais et le critère de bascule.",
                   "Appliquer le protocole fourni en faisant varier la lumière et en relevant le seuil dans les deux sens.",
                   "Le seuil mesuré est comparé à l’exigence et les écarts sont expliqués.")),
        activite("C4.3", "Schématiser la chaîne d’information de la pergola",
                 "Dessine la chaîne d’information de la pergola : capteur d’eau (pluie et niveau d’eau), traitement, lames et éclairage. Fais ensuite valider le schéma par des essais pluie/sec.",
                 ["Place chaque constituant dans acquérir, traiter ou commander.", "Indique les données et leur format sur chaque flèche.", "Crée les événements pluie et sec et compare les réactions au schéma."],
                 C("4e", "PDF p. 31-32, 56", "Associer les constituants de la chaîne d’information à leur fonction et valider par événements.",
                   "Comprendre et valider l’automatisme d’une pergola.",
                   "Produire un schéma bloc avec constituants, données et formats.",
                   "Créer les événements pluie et sec puis comparer chaque réaction au schéma.",
                   "Le schéma est exact et tous les comportements observés y sont reliés.")),
        activite("C4.4", "Analyser les engrenages du portail",
                 "Sur la maquette du portail, identifie la roue menante et la roue menée, leur sens de rotation et leur nombre de dents. Calcule le rapport de transmission et explique son effet sur le mouvement et la sécurité.",
                 ["Repère visuellement les deux roues et leur contact.", "Compte les dents des deux roues. Si l’une n’est qu’un secteur denté, estime le nombre de dents de la roue entière, puis calcule le rapport menée/menante.", "Relie le rapport au couple, à la vitesse et au risque d’écrasement."],
                 C("5e", "PDF p. 28, 50", "Identifier un mécanisme de transmission dans un prototype.",
                   "Comprendre la transmission du mouvement du portail et sa sécurité.",
                   "Nommer les roues, compter les dents et calculer le rapport de transmission.",
                   "Observer le mécanisme en mouvement et vérifier le sens et le rapport calculés.",
                   "Le rapport et ses effets sur vitesse, couple et sécurité sont correctement expliqués.")),
        activite("C4.5", "Exploiter les données de supervision dans un tableur",
                 "Ouvre donnees/temperature_supervision.csv dans un tableur. Vérifie les formats, filtre les températures supérieures à 25 °C, trie les mesures et décris en langage naturel le comportement de la station.",
                 ["Contrôle le type de chaque colonne avant les calculs. À l’importation, indique la virgule comme séparateur de colonnes et le point comme signe décimal.", "Utilise un filtre puis un tri sans modifier le fichier source.", "Relie les lignes filtrées à l’état de la porte et au niveau de lumière."],
                 C("4e", "PDF p. 32-33", "Analyser une table de données de supervision d’un OST.",
                   "Comprendre le fonctionnement d’une station météo à partir de ses données.",
                   "Identifier formats, filtrage, tri et relations entre descripteurs.",
                   "Exploiter le CSV fourni dans un tableur avec filtre et tri, puis rédiger une description.",
                   "Les formats sont validés et la description est étayée par les lignes filtrées.")),
        activite("C4.6", "Comparer deux éclairages en projet collaboratif",
                 "En groupe, compare un lampadaire classique et une solution LED solaire selon l’énergie, la réparabilité, la recyclabilité et le cycle de vie. Préparez un argumentaire pour justifier votre choix.",
                 ["Répartissez les critères et les recherches dans le groupe.", "Complétez un tableau comparatif avec des sources identifiées.", "Présentez le choix, ses avantages et ses limites lors d’une revue de projet."],
                 C("3e", "PDF p. 21-23, 41-42", "Choisir un OST en argumentant son cycle de vie dans un projet de groupe.",
                   "Choisir une solution d’éclairage en tenant compte du développement durable.",
                   "Construire une analyse multicritère collaborative et argumentée.",
                   "Organiser une revue de projet avec tableau comparatif, sources et présentation orale.",
                   "Le choix est justifié par des critères explicites et les limites sont discutées par le groupe.")),
        activite("C4.7", "Comprendre le routage sans ordinateur",
                 "Utilise la fiche aide/reseau/routage_cycle4.html. Avec la topologie et les tables de routage fournies, explique le trajet de la requête et de sa réponse, puis justifie la nécessité du routage.",
                 ["Surligne les réseaux traversés dans chaque sens.", "Associe chaque passage d’un routeur à l’autre à une ligne des tables fournies. Les autres étapes utilisent la passerelle ou un réseau directement relié.", "Explique ce qui arriverait si une route était absente."],
                 C("3e", "PDF p. 34-35", "Justifier un protocole de routage lors d’une activité débranchée avec table fournie.",
                   "Comprendre la communication entre un réseau local et un serveur distant.",
                   "Lire une topologie et associer chaque passage entre routeurs aux routes fournies.",
                   "Résoudre l’aller-retour sur papier avec les tables fournies, sans simulation.",
                   "Les deux trajets et le rôle de chaque route sont expliqués correctement.")),
        activite("C4.8", "Chiffrer pour protéger les échanges",
                 "Utilise la fiche aide/reseau/chiffrement_cycle4.html. Compare HTTP et HTTPS, puis explique comment le chiffrement contribue à la confidentialité et à l’intégrité des mesures transmises.",
                 ["Distinge lire un message et le modifier sans être détecté.", "Relie chaque propriété à un risque du scénario.", "Justifie le choix du protocole pour la station météo."],
                 C("3e", "PDF p. 35", "Justifier la confidentialité et l’intégrité par le chiffrement.",
                   "Protéger les données personnelles et les mesures transmises par un OST.",
                   "Analyser les risques de lecture et de modification et associer une protection à chaque risque.",
                   "Résoudre le scénario de la fiche et justifier HTTP ou HTTPS pour chaque échange.",
                   "Confidentialité, intégrité et limites du chiffrement sont distinguées et justifiées.")),
    ]
    return {"id": "c4", "titre": "Cycle 4 — Analyser, expérimenter et valider", "classe": "5e-4e-3e",
            "notion": "Des situations technologiques avec analyse, protocole et validation",
            "independant": True, "exercices": activites}


CSV = """horodatage,temperature,lumiere,porte
2026-12-01T08:00:00,18.2,120,0
2026-12-01T08:05:00,18.4,135,0
2026-12-01T08:10:00,18.9,190,1
2026-12-01T08:15:00,19.3,260,1
2026-12-01T08:20:00,19.8,340,0
2026-12-01T08:25:00,20.4,420,0
2026-12-01T08:30:00,21.1,510,1
2026-12-01T08:35:00,21.8,580,1
2026-12-01T08:40:00,22.6,650,0
2026-12-01T08:45:00,23.4,720,0
2026-12-01T08:50:00,24.1,780,1
2026-12-01T08:55:00,24.8,760,1
2026-12-01T09:00:00,25.3,700,0
2026-12-01T09:05:00,25.8,640,0
2026-12-01T09:10:00,26.2,590,1
2026-12-01T09:15:00,26.5,520,1
2026-12-01T09:20:00,26.1,450,0
2026-12-01T09:25:00,25.6,380,0
2026-12-01T09:30:00,25.0,300,1
2026-12-01T09:35:00,24.4,240,1
"""

ROUTAGE_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Cycle 4 — Routage débranché</title>
<style>body{font-family:Arial,sans-serif;max-width:900px;margin:2em auto;line-height:1.5;color:#222}table{border-collapse:collapse;width:100%;margin:1em 0}th,td{border:1px solid #777;padding:.5em;text-align:left}.schema{padding:1em;background:#f2f2f2;font-family:monospace}@media print{body{margin:0}.no-print{display:none}}</style></head>
<body><h1>Activité débranchée — tables de routage fournies</h1>
<p><b>C4.7 · 3e · PDF p. 34-35.</b> Aucun ordinateur n’est nécessaire. Lis la topologie et les tables, puis réponds aux questions sur papier.</p>
<h2>1. Topologie</h2><p class="schema">micro:bit 192.168.1.10/24 — Switch — Routeur 1 (172.16.0.1) === 172.16.0.0/24 === (172.16.0.2) Routeur 2 — Serveur MQTT 10.0.0.5/24</p>
<p>La micro:bit a pour passerelle 192.168.1.1. Le serveur a pour passerelle 10.0.0.1.</p>
<h2>2. Tables fournies</h2><p>Les réseaux directement reliés à un routeur ne figurent pas dans sa table : il les connaît déjà.</p><h3>Routeur 1</h3><table><tr><th>Réseau destination</th><th>Masque</th><th>Via</th></tr><tr><td>10.0.0.0</td><td>255.255.255.0</td><td>172.16.0.2</td></tr></table>
<h3>Routeur 2</h3><table><tr><th>Réseau destination</th><th>Masque</th><th>Via</th></tr><tr><td>192.168.1.0</td><td>255.255.255.0</td><td>172.16.0.1</td></tr></table>
<h2>3. Questions</h2><ol><li>Trace le trajet de la requête de 192.168.1.10 vers 10.0.0.5 en associant chaque passage d’un routeur à l’autre à une ligne des tables.</li><li>Trace le trajet de la réponse en sens inverse.</li><li>Explique pourquoi le routeur 2 a besoin de la route vers 192.168.1.0.</li><li>Que deviendrait la réponse si cette route était absente ?</li></ol>
<p><b>Critère de réussite :</b> les deux trajets et le rôle de chaque route sont justifiés sans utiliser la simulation.</p>
</body></html>"""

CHIFFREMENT_HTML = """<!DOCTYPE html>
<html lang="fr"><head><meta charset="utf-8"><title>Cycle 4 — Chiffrement et intégrité</title>
<style>body{font-family:Arial,sans-serif;max-width:900px;margin:2em auto;line-height:1.5;color:#222}table{border-collapse:collapse;width:100%;margin:1em 0}th,td{border:1px solid #777;padding:.5em;text-align:left}@media print{body{margin:0}}</style></head>
<body><h1>Chiffrement, confidentialité et intégrité</h1>
<p><b>C4.8 · 3e · PDF p. 35.</b> Lis le scénario et réponds sans ressource externe.</p>
<h2>Scénario</h2><p>Une station météo transmet la température et la position d’une salle à un serveur. Un élève utilise le WiFi du collège. Une autre personne peut observer le réseau local.</p>
<table><tr><th>Protocole</th><th>Ce qu’un observateur peut faire</th><th>Protection attendue</th></tr>
<tr><td>HTTP</td><td>Lire les requêtes et les mesures si aucune autre protection n’est présente.</td><td>Aucune confidentialité apportée par HTTP seul.</td></tr>
<tr><td>HTTPS</td><td>Observer les métadonnées visibles, mais pas lire directement le contenu chiffré.</td><td>Confidentialité et vérification de l’intégrité du contenu en transit.</td></tr></table>
<h2>Questions</h2><ol><li>Quelle information personnelle ou sensible le scénario fait-il circuler ?</li><li>Distingue le risque de lecture et le risque de modification.</li><li>Associe confidentialité et intégrité à une protection et à un risque.</li><li>Justifie HTTP ou HTTPS pour la station. Le chiffrement protège-t-il contre toutes les menaces ?</li></ol>
<p><b>Critère de réussite :</b> les deux propriétés et les limites du chiffrement sont distinguées et justifiées.</p>
</body></html>"""


# Référentiel de sélection des exercices. Les grandes compétences sont des regroupements
# pédagogiques des objectifs du PDF ; les identifiants précis sont portés par les exercices.
def Objectif(identifiant, titre, classes, reference):
    return {"id": identifiant, "titre": titre, "classes": classes, "reference": reference}


def Competence(identifiant, titre, reference, objectifs):
    return {"id": identifiant, "titre": titre, "reference": reference, "objectifs": objectifs}


COMPETENCES_CYCLE4 = [
    Competence("programmation", "Analyser, réaliser et mettre au point un programme", "PDF p. 39-40, 57-59", [
        Objectif("programmation.analyser", "Analyser un programme fourni et identifier ses entrées et ses sorties", ["5e"], "PDF p. 39, 57-58"),
        Objectif("programmation.modifier", "Modifier les paramètres d’un programme et tester ses effets", ["5e"], "PDF p. 39, 58"),
        Objectif("programmation.sequence", "Réaliser une séquence simple d’instructions", ["5e"], "PDF p. 39, 58"),
        Objectif("programmation.iterations", "Utiliser des instructions itératives et leurs paramètres", ["5e"], "PDF p. 39"),
        Objectif("programmation.conditions", "Programmer une instruction conditionnelle à partir d’une entrée", ["5e", "4e"], "PDF p. 39, 58"),
        Objectif("programmation.variables", "Utiliser des variables et des opérateurs arithmétiques", ["5e", "4e"], "PDF p. 39-40, 58"),
        Objectif("programmation.logique", "Combiner des conditions avec les opérateurs ET, OU et NON", ["4e"], "PDF p. 40, 58"),
        Objectif("programmation.evenement", "Déclencher une séquence d’instructions par un événement", ["4e"], "PDF p. 40, 58-59"),
        Objectif("programmation.algorithme", "Modifier un algorithme et compléter un programme", ["4e"], "PDF p. 40, 58"),
        Objectif("programmation.fonctions", "Structurer un programme avec des fonctions", ["3e"], "PDF p. 59"),
        Objectif("programmation.python", "Associer les blocs et le texte Python dans les deux sens", ["3e"], "PDF p. 40"),
        Objectif("programmation.concevoir", "Concevoir, tester et mettre au point un algorithme", ["3e"], "PDF p. 57-59"),
        Objectif("programmation.ia", "Entraîner, tester et intégrer un modèle d’IA de classification", ["3e"], "PDF p. 59"),
    ]),
    Competence("donnees", "Structurer et traiter les données d’un OST", "PDF p. 32-33", [
        Objectif("donnees.acquerir", "Acquérir une grandeur et identifier la donnée produite", ["5e", "4e"], "PDF p. 31-33"),
        Objectif("donnees.structurer", "Structurer et parcourir une liste de données", ["4e"], "PDF p. 40"),
        Objectif("donnees.table", "Filtrer, trier et analyser une table de supervision", ["4e"], "PDF p. 32-33"),
    ]),
    Competence("chaines", "Décrire et commander les chaînes d’un OST", "PDF p. 27-32, 50", [
        Objectif("chaines.capteurs", "Identifier les capteurs, les IHM et les actionneurs d’un OST", ["5e"], "PDF p. 31"),
        Objectif("chaines.information", "Associer les constituants de la chaîne d’information à leur fonction", ["4e"], "PDF p. 31-32"),
        Objectif("chaines.energie", "Commander un actionneur dans la chaîne d’énergie", ["4e"], "PDF p. 27-28"),
        Objectif("chaines.transmission", "Identifier un mécanisme de transmission du mouvement", ["5e"], "PDF p. 28, 50"),
        Objectif("chaines.securite", "Coordonner des actionneurs en intégrant une contrainte de sécurité", ["4e"], "PDF p. 20, 27-28"),
    ]),
    Competence("performance", "Mesurer et valider les performances d’un OST", "PDF p. 23-24, 57", [
        Objectif("performance.protocole-fourni", "Mesurer une performance à partir d’un protocole fourni", ["5e"], "PDF p. 23-24"),
        Objectif("performance.appareils", "Choisir les appareils et mesurer une performance à partir d’un protocole", ["4e"], "PDF p. 23-24"),
        Objectif("performance.protocole", "Définir un protocole et valider le comportement d’un OST", ["3e"], "PDF p. 24, 57"),
    ]),
    Competence("reseau-local", "Comprendre et dépanner un réseau local", "PDF p. 34-35", [
        Objectif("reseau.topologie", "Identifier les composants et la topologie d’un réseau local", ["5e"], "PDF p. 34"),
        Objectif("reseau.ip", "Paramétrer une adresse IP fixe pour ajouter un objet connecté", ["4e"], "PDF p. 35"),
        Objectif("reseau.depannage", "Résoudre un problème de communication dans un réseau local", ["4e"], "PDF p. 35"),
    ]),
    Competence("objets-communicants", "Faire communiquer des objets et protéger les échanges", "PDF p. 35, 53-54", [
        Objectif("objets.interface", "Interfacer un objet technique avec un réseau", ["4e"], "PDF p. 53"),
        Objectif("objets.routage", "Justifier le routage avec une table de routage fournie", ["3e"], "PDF p. 34-35"),
        Objectif("objets.deux-ost", "Interfacer deux objets techniques communicants", ["3e"], "PDF p. 54"),
        Objectif("objets.chiffrement", "Justifier la confidentialité et l’intégrité par le chiffrement", ["3e"], "PDF p. 35"),
    ]),
    Competence("choix-ost", "Choisir un OST et argumenter ce choix", "PDF p. 21-23", [
        Objectif("choix.criteres", "Comparer des OST selon des critères et leur cycle de vie", ["3e"], "PDF p. 21-23"),
    ]),
]

# Une valeur par niveau est complétée ou remplacée par les cas particuliers ci-dessous.
COMPETENCES_PAR_NIVEAU = {
    "n1": ["programmation.sequence"],
    "n2": ["programmation.iterations"],
    "n4": ["programmation.conditions"],
    "n5": ["donnees.acquerir", "chaines.capteurs"],
    "n3": ["programmation.evenement"],
    "n6": ["chaines.information", "chaines.capteurs"],
    "n7": ["chaines.energie"],
    "n8": ["donnees.structurer", "programmation.variables"],
    "sA": ["programmation.analyser", "programmation.modifier"],
    "sB": ["programmation.variables"],
    "sC": ["programmation.fonctions"],
    "sD": ["programmation.ia"],
    "n9": ["programmation.algorithme", "chaines.information", "chaines.energie"],
    "n10": ["programmation.algorithme", "chaines.information", "chaines.energie"],
    "n11": ["programmation.algorithme", "chaines.information", "chaines.energie"],
    "n12": ["donnees.acquerir", "programmation.algorithme", "chaines.information"],
    "k1": ["programmation.sequence", "programmation.iterations"],
    "k2": ["donnees.acquerir", "programmation.conditions", "chaines.capteurs"],
    "k3": ["chaines.energie", "chaines.securite", "programmation.conditions"],
    "k4": ["chaines.securite", "programmation.algorithme"],
    "ts1": ["chaines.information", "chaines.energie"],
    "ts2": ["chaines.energie", "chaines.securite"],
    "R5": ["reseau.topologie"],
    "R4": ["reseau.ip", "reseau.depannage"],
    "R3": ["objets.routage"],
}

COMPETENCES_PAR_EXERCICE = {
    "4.1": ["programmation.evenement", "programmation.variables"],
    "4.4": ["programmation.evenement", "programmation.variables"],
    "6.3": ["chaines.information", "donnees.acquerir"],
    "6.4": ["chaines.information", "donnees.acquerir", "programmation.conditions"],
    "6.5": ["chaines.information", "programmation.evenement"],
    "6.6": ["chaines.information", "programmation.conditions"],
    "7.1": ["chaines.energie", "programmation.sequence"],
    "7.2": ["chaines.energie", "programmation.sequence"],
    "7.3": ["chaines.energie", "programmation.algorithme"],
    "7.4": ["chaines.energie", "programmation.algorithme"],
    "8.1": ["donnees.structurer", "programmation.variables"],
    "8.3": ["donnees.structurer", "programmation.variables"],
    "8.4": ["donnees.structurer", "donnees.acquerir", "programmation.algorithme"],
    "5.6": ["donnees.structurer", "donnees.acquerir"],
    "A.6": ["programmation.analyser", "programmation.modifier", "programmation.algorithme"],
    "B.1": ["programmation.variables", "donnees.acquerir"],
    "B.2": ["programmation.variables"],
    "B.3": ["programmation.variables"],
    "B.4": ["programmation.logique", "programmation.conditions"],
    "A.4": ["programmation.variables", "programmation.evenement"],
    "B.5": ["programmation.logique"],
    "B.6": ["programmation.logique"],
    "5.5": ["donnees.acquerir", "programmation.conditions"],
    "C.3": ["programmation.python"],
    "C.4": ["programmation.python", "programmation.conditions"],
    "9.6": ["programmation.concevoir", "performance.protocole"],
    "10.6": ["programmation.concevoir", "performance.protocole"],
    "11.6": ["programmation.concevoir", "performance.protocole"],
    "12.6": ["programmation.concevoir", "performance.protocole", "donnees.acquerir"],
    "K1.3": ["programmation.evenement", "chaines.securite"],
    "K2.2": ["donnees.acquerir", "performance.protocole-fourni", "chaines.capteurs"],
    "K2.3": ["donnees.acquerir", "programmation.conditions", "performance.protocole-fourni"],
    "K3.1": ["chaines.energie", "chaines.securite", "programmation.sequence"],
    "K3.4": ["chaines.energie", "chaines.securite", "programmation.algorithme"],
    "P1": ["chaines.information", "chaines.energie", "programmation.sequence"],
    "P2": ["chaines.information", "chaines.energie", "programmation.evenement"],
    "P3": ["chaines.information", "chaines.energie", "programmation.sequence"],
    "P4": ["chaines.information", "chaines.energie", "programmation.conditions"],
    "P5": ["chaines.information", "chaines.energie", "programmation.evenement"],
    "G1": ["chaines.energie", "chaines.securite", "programmation.evenement"],
    "G2": ["chaines.energie", "chaines.securite", "programmation.conditions"],
    "G3": ["chaines.energie", "chaines.securite", "programmation.conditions"],
    "G4": ["chaines.energie", "chaines.securite", "programmation.conditions"],
    "G5": ["chaines.energie", "chaines.securite", "programmation.analyser", "programmation.modifier"],
    "R4.1": ["reseau.ip"],
    "R4.2": ["reseau.ip", "reseau.depannage"],
    "R4.3": ["reseau.ip", "reseau.depannage"],
    "R4.4": ["objets.interface", "reseau.ip"],
    "R4.5": ["objets.interface", "reseau.ip"],
    "R5.2": ["objets.interface", "reseau.ip"],
    "R5.5": ["objets.interface", "donnees.acquerir"],
    "R3.3": ["objets.routage", "objets.interface"],
    "R3.4": ["objets.routage", "objets.deux-ost"],
    "R3.5": ["objets.routage", "objets.deux-ost"],
    "R5.4": ["objets.routage", "reseau.depannage"],
    "C4.1": ["performance.protocole", "programmation.concevoir"],
    "C4.2": ["performance.appareils", "donnees.acquerir"],
    "C4.3": ["chaines.information", "programmation.evenement"],
    "C4.4": ["chaines.transmission"],
    "C4.5": ["donnees.table"],
    "C4.6": ["choix.criteres"],
    "C4.7": ["objets.routage"],
    "C4.8": ["objets.chiffrement"],
}

# Les mesures et les projets de robots valent aussi pour le filtre « performance ».
for _prefixe in ("9", "10", "11", "12"):
    for _suffixe in ("3", "4"):
        _id = _prefixe + "." + _suffixe
        if _id not in COMPETENCES_PAR_EXERCICE:
            COMPETENCES_PAR_EXERCICE[_id] = list(COMPETENCES_PAR_NIVEAU["n" + _prefixe]) + ["performance.appareils"]


def ajouter_competences(data):
    """Ajoute le référentiel et les tags sans modifier les métadonnées cycle4."""
    # Conserver l’ordre du référentiel dans les listes portées par les exercices.
    ordre = {o["id"]: i for i, o in enumerate(o for c in COMPETENCES_CYCLE4 for o in c["objectifs"])}
    for niveau in data["niveaux"]:
        for exercice in niveau.get("exercices", []):
            ids = COMPETENCES_PAR_EXERCICE.get(exercice["id"], COMPETENCES_PAR_NIVEAU.get(niveau["id"], []))
            inconnus = set(ids) - set(ordre)
            assert not inconnus, (exercice["id"], inconnus)
            assert ids, "Exercice sans compétence : " + exercice["id"]
            exercice["competences"] = sorted(set(ids), key=ordre.__getitem__)
    data["referentiel_competences"] = {
        "document": "Projet d’aménagement des programmes de technologie du cycle 4",
        "date": "juin 2025",
        "statut": "Regroupements pédagogiques non engageants ; les correspondances ne constituent pas une certification officielle.",
        "selection": "Les identifiants portés par les exercices sont les objectifs précis. Une grande compétence sélectionnée inclut tous ses objectifs ; plusieurs sélections forment une union.",
        "competences": COMPETENCES_CYCLE4,
    }


def octets_lf(contenu):
    return contenu.replace("\r\n", "\n").replace("\r", "\n").encode("utf-8")


def ecrire_si_change(chemin, contenu):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    octets = octets_lf(contenu)
    if not chemin.exists() or chemin.read_bytes() != octets:
        chemin.write_bytes(octets)


def main():
    data = json.loads(FICHIER.read_text(encoding="utf-8"))
    ids_avant = {e["id"] for n in data["niveaux"] for e in n.get("exercices", [])}
    tous = {e["id"]: e for n in data["niveaux"] for e in n.get("exercices", [])}
    niveaux = {n["id"]: n for n in data["niveaux"]}

    # Retire les exercices déplacés et l’ancien niveau c4 avant de les réinsérer dans un ordre stable.
    for niveau in data["niveaux"]:
        niveau["exercices"] = [e for e in niveau.get("exercices", []) if e["id"] not in DEPLACES]
    data["niveaux"] = [n for n in data["niveaux"] if n["id"] != "c4"]
    niveaux = {n["id"]: n for n in data["niveaux"]}
    for niveau_id, ordre in ORDRES_EXERCICES.items():
        niveaux[niveau_id]["exercices"] = [tous[identifiant] for identifiant in ordre]

    # Titres et classes après réorganisation.
    for niveau in data["niveaux"]:
        if re.fullmatch(r"n(?:[1-9]|1[0-2])", niveau["id"]):
            niveau["titre"] = re.sub(r"^Niveau \d+ — ", "", niveau["titre"])
    niveaux["n3"].update(titre="Réagir à une action par événement", classe="4e", independant=True,
                         notion="Déclencher une séquence par un événement")
    niveaux["n4"].update(titre="Décider avec des conditions", classe="5e", notion="Conditions, entrées et sorties")
    niveaux["n5"].update(titre="Capteurs et mesures", classe="5e", notion="Acquérir et utiliser une grandeur physique")
    niveaux["n8"]["classe"] = "4e"
    niveaux["ts2"]["notion"] = "Piloter un portail : servomoteur, temporisation, voyant et dépannage"

    par_id = {e["id"]: e for n in data["niveaux"] for e in n.get("exercices", [])}

    # Feu orange : textes, indices et attente qui suit directement l’état orange.
    for identifiant in ["K1.2", "K1.3"]:
        exercice = par_id[identifiant]
        remplacer_textes(exercice, "orange pendant 1 seconde", "orange pendant 3 secondes")
        remplacer_textes(exercice, "attendre 1 s", "attendre 3 s")
        corriger_attente_orange(exercice.get("solution", {}))

    # Double sens blocs <-> Python : la phrase reste dans l’introduction, avant le code.
    for identifiant in ["C.3", "C.4"]:
        exercice = par_id[identifiant]
        ajout = " Transcris ensuite tes blocs en Python et compare les deux versions dans les deux sens."
        exercice["consigne"] = exercice["consigne"].replace(ajout, "")
        if ajout.strip() not in exercice["consigne"]:
            introduction, separateur, code = exercice["consigne"].partition("\n\n")
            introduction = introduction.rstrip()
            if introduction.endswith(":"):
                introduction = introduction[:-1].rstrip() + "."
            introduction = re.sub(r"\s+\.", ".", introduction)
            exercice["consigne"] = introduction + ajout + separateur + code

    # R3.2 : tables fournies, activité débranchée préalable puis validation simulée.
    r32 = par_id["R3.2"]
    r32["depart_reseau"] = copy.deepcopy(r32["solution_reseau"])
    # Le plan de départ est déjà juste : seul un ping réellement envoyé (et sa réponse) prouve le travail.
    r32["regle"] = {"reseau": {"ping_envoye": {"de": "micro:bit 1", "vers": "10.0.0.5"}}}
    r32["consigne"] = ("Après l’activité débranchée C4.7 sur la fiche aide/reseau/routage_cycle4.html, "
                       "utilise les tables de routage fournies pour vérifier dans la simulation le ping de la micro:bit 1 "
                       "vers 10.0.0.5 et sa réponse. Explique le trajet aller-retour sans modifier les tables.")
    r32["indices"] = [
        "Sur la fiche C4.7, associe chaque passage d’un routeur à l’autre, à l’aller et au retour, à une route fournie.",
        "Dans la simulation, lance le ping et observe le journal aller-retour sans modifier les tables.",
        "Explique le rôle de la route du routeur 2 vers 192.168.1.0.",
    ]

    # R3.5 : une solution autonome pour chaque carte du multi-éditeur.
    r35 = par_id["R3.5"]
    carte1 = copy.deepcopy(r35["solution"])
    carte2 = copy.deepcopy(par_id["R4.5"]["solution"])
    remplacer_textes(carte2, "192.168.1.50", "10.0.0.5")
    remplacer_textes(carte2, "classe/annonce", "classe/salut")
    r35["solutions_par_carte"] = {"Carte 1": carte1, "Carte 2": carte2}

    # Nouveau niveau puis ordre déterministe des niveaux et des exercices.
    data["niveaux"].append(niveau_c4())
    niveaux = {n["id"]: n for n in data["niveaux"]}
    data["niveaux"] = [niveaux[identifiant] for identifiant in ORDRE_NIVEAUX]

    # Métadonnées autonomes dans chaque exercice, y compris pour les futures séances.
    for niveau in data["niveaux"]:
        for exercice in niveau.get("exercices", []):
            if niveau["id"] == "c4":
                exercice["cycle4"]["validation"] = "enseignant"
                continue
            cycle4 = copy.deepcopy(DEFAUTS[niveau["id"]])
            cycle4.update(SURCHARGES.get(exercice["id"], {}))
            if niveau["id"] in {"k1", "k2", "k3", "k4", "ts1", "ts2"}:
                types = types_blocs(exercice.get("solution")) | types_blocs(exercice.get("depart"))
                if any(t.startswith("lorsque_") for t in types) or exercice["id"] in {"K4.1", "P5", "G5"}:
                    cycle4.update(classe="4e", reference="PDF p. 20, 27, 40, 58")
            cycle4["validation"] = validation(exercice)
            exercice["cycle4"] = {cle: cycle4[cle] for cle in CHAMPS}

    data["referentiel_cycle4"] = {
        "document": "Projet d’aménagement des programmes de technologie du cycle 4",
        "date": "juin 2025",
        "statut": "Projet de document non engageant à ce stade (page 1) ; les correspondances sont pédagogiques et non une certification officielle.",
        "validation": "structure = blocs attendus ; comportement = fait exécuté vérifié ; enseignant = analyse ou production à corriger.",
    }
    data["aide_cycle4"] = (
        "Chaque exercice contient un objet cycle4 autonome avec classe, reference, objectif, besoin, analyse, "
        "protocole, critere et validation. La classe et les pages PDF indiquent l’ancrage pédagogique ; le matériel "
        "EasyBloc reste un support choisi. « structure » signale seulement les blocs attendus et ne rapporte pas de "
        "réussite comportementale ; « comportement » vérifie un fait exécuté (ping, web ou MQTT) ; « enseignant » "
        "demande une correction humaine. Les activités C4 utilisent des protocoles et des productions à valider par "
        "l’enseignant. Conserver les IDs lors des modifications : ils relient les progressions sauvegardées. "
        "Le référentiel referentiel_competences et le tableau competences de chaque exercice alimentent le filtre "
        "de préparation de séance ; ces tags sont des objectifs précis, regroupés par grande compétence."
    )
    ajouter_competences(data)

    ids_apres = [e["id"] for n in data["niveaux"] for e in n.get("exercices", [])]
    assert len(ids_apres) == len(set(ids_apres)), "IDs dupliqués"
    assert ids_avant.issubset(ids_apres), "Des exercices existants ont été perdus"
    for niveau in data["niveaux"]:
        for exercice in niveau.get("exercices", []):
            assert set(exercice["cycle4"]) == set(CHAMPS), exercice["id"]
            assert all(exercice["cycle4"][cle] for cle in CHAMPS), exercice["id"]

    FICHIER.write_bytes(octets_lf(json.dumps(data, ensure_ascii=False, indent=2) + "\n"))
    ecrire_si_change(RACINE / "donnees" / "temperature_supervision.csv", CSV)
    ecrire_si_change(RACINE / "aide" / "reseau" / "routage_cycle4.html", ROUTAGE_HTML)
    ecrire_si_change(RACINE / "aide" / "reseau" / "chiffrement_cycle4.html", CHIFFREMENT_HTML)

    spec = RACINE / "app.spec"
    texte = spec.read_text(encoding="utf-8")
    entrees = ["('donnees/temperature_supervision.csv', 'donnees')", "('langue-cycle4-en.js', '.')", "('competences.js', '.')"]
    for entree in entrees:
        if entree not in texte:
            texte = texte.replace("('seances.js', '.')", "('seances.js', '.'), " + entree, 1)
    spec.write_bytes(octets_lf(texte))

    print(f"OK : {len(data['niveaux'])} niveaux, {len(ids_apres)} exercices, métadonnées cycle 4 et compétences complètes.")


if __name__ == "__main__":
    main()
