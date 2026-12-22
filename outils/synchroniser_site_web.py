"""Synchronise les fichiers applicatifs modifiés vers site_web/.

Usage :
    python outils/synchroniser_site_web.py          # copie les fichiers
    python outils/synchroniser_site_web.py --check # vérifie sans écrire
"""

import argparse
import hashlib
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
FICHIERS = [
    "index.html",
    "readme.txt",
    "exercices.json",
    "exercices.js",
    "seances.js",
    "competences.js",
    "langue-cycle4-en.js",
    "donnees/temperature_supervision.csv",
    "aide/reseau/routage_cycle4.html",
    "aide/reseau/chiffrement_cycle4.html",
]


def empreinte(chemin):
    return hashlib.sha256(chemin.read_bytes()).hexdigest()


def main():
    parseur = argparse.ArgumentParser(description=__doc__)
    parseur.add_argument("--check", action="store_true", help="vérifie sans modifier site_web")
    args = parseur.parse_args()
    differences = []
    for relatif in FICHIERS:
        source = RACINE / relatif
        copie = RACINE / "site_web" / relatif
        if not source.is_file():
            raise FileNotFoundError(source)
        if not copie.is_file() or empreinte(source) != empreinte(copie):
            differences.append(relatif)
            if not args.check:
                copie.parent.mkdir(parents=True, exist_ok=True)
                copie.write_bytes(source.read_bytes())
                print("Copié :", relatif)
    if args.check:
        if differences:
            for relatif in differences:
                print("Différent :", relatif)
            raise SystemExit(1)
        print(f"OK : {len(FICHIERS)} fichiers synchronisés dans site_web/.")
    else:
        print(f"Synchronisation terminée : {len(differences)} fichier(s) copié(s).")


if __name__ == "__main__":
    main()
