"""Recepteur Ecowitt (protocole « Ecowitt » personnalise, POST /ecowitt).

Enregistre les mesures dans quatre series de CSV mensuels (source de
reference, voir stockage.py : mensuel/, archives/) et,
si INFLUX_URL est defini, les copie dans InfluxDB pour Grafana. Une panne
d'InfluxDB n'interrompt jamais l'ecriture des CSV : l'historique manquant
peut etre recharge ensuite avec import_csv.py.
"""

import csv
import math
import os
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from urllib.parse import parse_qs

import influx
import stockage

dossier = Path(os.environ.get("DOSSIER_DONNEES", "/donnees"))
dossier.mkdir(parents=True, exist_ok=True)

mois_en_cours = None


def preparer_mois(instant):
    """Au demarrage et a chaque changement de mois (UTC) : migration des
    anciens fichiers uniques puis archivage des mois termines. Une erreur est
    journalisee sans jamais empecher l'ecriture des mesures."""
    global mois_en_cours
    mois = stockage.mois_de(instant)
    if mois == mois_en_cours:
        return
    try:
        for message in stockage.migrer_anciens(dossier):
            print(message)
        for message in stockage.archiver_mois_passes(dossier, mois):
            print(message)
    except Exception as erreur:
        print(f"Archivage/migration non fait, nouvel essai au prochain demarrage : {erreur}")
    mois_en_cours = mois


def fichier(nom, instant):
    return stockage.chemin_mensuel(dossier, nom, stockage.mois_de(instant))

config_influx = influx.configuration()
influx_en_panne = False


def copier_dans_influx(lignes):
    """Ecriture non bloquante : journalise seulement les changements d'etat."""
    global influx_en_panne
    if config_influx is None:
        return
    try:
        influx.ecrire(lignes, config_influx)
    except Exception as erreur:  # reseau, authentification, etc.
        if not influx_en_panne:
            print(f"InfluxDB indisponible, CSV seuls conserves : {erreur}")
        influx_en_panne = True
        return
    if influx_en_panne:
        print("InfluxDB de nouveau disponible")
    influx_en_panne = False

champs_pluie = {
    "rainratein": "intensite_mm_h",
    "eventrainin": "episode_mm",
    "hourlyrainin": "horaire_mm",
    "dailyrainin": "journalier_mm",
    "weeklyrainin": "hebdomadaire_mm",
    "monthlyrainin": "mensuel_mm",
    "yearlyrainin": "annuel_mm",
    "totalrainin": "total_mm"
}

champs_meteo = {
    "baromrelin": ("pression_relative_hpa", 33.8638866667, 2),
    "baromabsin": ("pression_absolue_hpa", 33.8638866667, 2),
    "solarradiation": ("rayonnement_solaire_w_m2", 1, 2),
    "co2": ("co2_ppm", 1, 0),
}

def relever_meteo(mesures):
    valeurs = []
    for champ, (_, facteur, decimales) in champs_meteo.items():
        try:
            mesure = float(mesures.get(champ, [""])[0]) * facteur
        except ValueError:
            mesure = math.nan
        valeur = ""
        if math.isfinite(mesure) and mesure >= 0:
            valeur = round(mesure, decimales) if decimales else round(mesure)
        valeurs.append(valeur)
    return valeurs

def enregistrer(fichier, colonnes, lignes):
    if not lignes:
        return
    fichier.parent.mkdir(parents=True, exist_ok=True)
    entete = not fichier.exists() or fichier.stat().st_size == 0
    with fichier.open("a", encoding="utf-8", newline="") as sortie:
        writer = csv.writer(sortie, delimiter=";")
        if entete:
            writer.writerow(colonnes)
        writer.writerows(lignes)

class Recepteur(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/ecowitt":
            self.send_error(404)
            return

        try:
            taille = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            taille = 0

        if not 0 < taille <= 65536:
            self.send_error(400)
            return

        contenu = self.rfile.read(taille).decode(
            "utf-8", errors="replace"
        )
        mesures = parse_qs(contenu)
        instant = datetime.now(timezone.utc).isoformat(
            timespec="seconds"
        )

        preparer_mois(instant)

        # Enregistrement des temperatures
        lignes_temp = []

        for canal, valeurs in mesures.items():
            if (
                canal.startswith("temp")
                and canal.endswith("f")
            ) or canal.startswith("tf_ch"):
                try:
                    celsius = (float(valeurs[0]) - 32) * 5 / 9
                    if not math.isfinite(celsius):
                        continue
                except ValueError:
                    continue

                lignes_temp.append([
                    instant,
                    canal,
                    round(celsius, 2)
                ])

        enregistrer(
            fichier("temperatures", instant),
            ["date_utc", "canal", "temperature_c"],
            lignes_temp
        )

        temperatures = {canal: celsius for _, canal, celsius in lignes_temp}
        lignes_etages = []
        # Le capteur exterieur (tempf / humidity) est ajoute comme une sonde de plus,
        # sans modifier les colonnes du fichier.
        for etage, canal in ((1, 1), (2, 2), ("exterieur", "")):
            temperature = temperatures.get(f"temp{canal}f", "")
            humidite = ""
            try:
                mesure = float(mesures.get(f"humidity{canal}", [""])[0])
                if 0 <= mesure <= 100:
                    humidite = round(mesure, 2)
            except ValueError:
                pass

            if temperature != "" or humidite != "":
                lignes_etages.append([instant, etage, temperature, humidite])

        enregistrer(
            fichier("sondes_etages", instant),
            ["date_utc", "etage", "temperature_c", "humidite_pct"],
            lignes_etages
        )

        # Enregistrement des precipitations
        ligne_pluie = [instant]
        nombre_pluie = 0

        for champ in champs_pluie:
            valeur = ""
            if champ in mesures:
                try:
                    mm = float(mesures[champ][0]) * 25.4
                    if math.isfinite(mm) and mm >= 0:
                        valeur = round(mm, 3)
                        nombre_pluie += 1
                except ValueError:
                    pass

            ligne_pluie.append(valeur)

        if nombre_pluie > 0:
            enregistrer(
                fichier("precipitations", instant),
                ["date_utc"] + list(champs_pluie.values()),
                [ligne_pluie]
            )

        valeurs_meteo = relever_meteo(mesures)
        if any(valeur != "" for valeur in valeurs_meteo):
            enregistrer(
                fichier("meteo_complement", instant),
                ["date_utc"] + [champ[0] for champ in champs_meteo.values()],
                [[instant] + valeurs_meteo]
            )

        points = [
            influx.ligne("temperature", {"canal": canal}, {"temperature_c": t}, instant)
            for _, canal, t in lignes_temp
        ]
        points += [
            influx.ligne(
                "etage",
                {"etage": etage},
                {"temperature_c": t, "humidite_pct": h},
                instant,
            )
            for _, etage, t, h in lignes_etages
        ]
        if nombre_pluie > 0:
            points.append(influx.ligne(
                "pluie", {}, dict(zip(champs_pluie.values(), ligne_pluie[1:])), instant
            ))
        points.append(influx.ligne(
            "meteo",
            {},
            dict(zip([champ[0] for champ in champs_meteo.values()], valeurs_meteo)),
            instant,
        ))
        copier_dans_influx(points)

        print(
            f"{instant} : "
            f"{len(lignes_temp)} temperatures, "
            f"{nombre_pluie} mesures pluviometriques, "
            f"{sum(valeur != '' for valeur in valeurs_meteo)} mesures meteo, "
            f"{len(lignes_etages)} sondes etages"
        )

        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

preparer_mois(datetime.now(timezone.utc))
print("Recepteur Ecowitt pret sur le port 8787")
print("Copie InfluxDB : " + (config_influx["url"] if config_influx else "desactivee"))
print("Collecte des temperatures, precipitations et mesures meteo complementaires")
HTTPServer(("0.0.0.0", 8787), Recepteur).serve_forever()
