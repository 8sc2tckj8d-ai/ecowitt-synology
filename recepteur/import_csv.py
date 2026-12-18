"""Import de l'historique CSV du recepteur dans InfluxDB.

Usage, dans le conteneur du recepteur deja demarre (nom visible dans
Container Manager, par exemple ecowitt-recepteur-1) :

    docker exec ecowitt-recepteur-1 python /app/import_csv.py
    docker exec ecowitt-recepteur-1 python /app/import_csv.py --depuis 2026-12-01
    docker exec ecowitt-recepteur-1 python /app/import_csv.py --essai

L'import est rejouable sans risque : un point de meme mesure, memes
etiquettes et meme horodatage remplace le precedent dans InfluxDB, sans
doublon. Il sert aussi a combler un trou apres une panne d'InfluxDB.
Sont lus : les CSV mensuels (mensuel/), les archives (archives/*.zip) et,
s'ils existent encore, les anciens fichiers uniques (temperatures.csv...).
"""

import argparse
import csv
import os
import sys
import time
from datetime import datetime, timezone

import influx
import stockage

TAILLE_LOT = 5000


def lire_arguments():
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument(
        "--dossier",
        default=os.environ.get("DOSSIER_DONNEES", "/donnees"),
        help="dossier des donnees (defaut : /donnees)",
    )
    analyseur.add_argument(
        "--depuis",
        help="n'importer que les mesures a partir de cette date (AAAA-MM-JJ, UTC)",
    )
    analyseur.add_argument(
        "--essai",
        action="store_true",
        help="compter et verifier les lignes sans rien envoyer",
    )
    return analyseur.parse_args()


def main():
    arguments = lire_arguments()
    config = influx.configuration()
    if config is None and not arguments.essai:
        sys.exit("INFLUX_URL n'est pas defini : rien a faire.")

    depuis = None
    if arguments.depuis:
        depuis = datetime.fromisoformat(arguments.depuis).replace(tzinfo=timezone.utc)

    total_envoye = 0
    total_rejete = 0
    debut = time.monotonic()

    for nom_schema, nom_source, ouvrir in stockage.sources_csv(arguments.dossier):
        lot, envoye, rejete = [], 0, 0
        with ouvrir() as entree:
            for enregistrement in csv.DictReader(entree, delimiter=";"):
                try:
                    if depuis and datetime.fromisoformat(enregistrement["date_utc"]) < depuis:
                        continue
                    point = influx.ligne_depuis_csv(nom_schema, enregistrement)
                except (KeyError, TypeError, ValueError):
                    point = None
                if point is None:
                    rejete += 1
                    continue
                lot.append(point)
                if len(lot) >= TAILLE_LOT:
                    if not arguments.essai:
                        influx.ecrire(lot, config, delai=60)
                    envoye += len(lot)
                    lot = []
        if lot:
            if not arguments.essai:
                influx.ecrire(lot, config, delai=60)
            envoye += len(lot)

        print(f"{nom_source} : {envoye} points importes, {rejete} lignes ignorees")
        total_envoye += envoye
        total_rejete += rejete

    action = "verifies (essai, rien envoye)" if arguments.essai else "importes"
    print(
        f"Total : {total_envoye} points {action}, {total_rejete} lignes ignorees, "
        f"{time.monotonic() - debut:.1f} s"
    )


if __name__ == "__main__":
    main()
