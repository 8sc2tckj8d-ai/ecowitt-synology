"""Ecriture des mesures dans InfluxDB (API de compatibilite v1, /write).

Module sans dependance externe, partage par le recepteur et par le script
d'import de l'historique CSV. La configuration vient de variables
d'environnement :

    INFLUX_URL       ex. http://influxdb:8086 (vide = ecriture desactivee)
    INFLUX_DB        base v1 associee au bucket (par defaut : meteo)
    INFLUX_USER      compte v1 en ecriture seule (par defaut : recepteur)
    INFLUX_PASSWORD  mot de passe de ce compte
"""

import base64
import math
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime

# Correspondance fichier CSV -> mesure InfluxDB et colonnes servant d'etiquettes
SCHEMA = {
    "temperatures.csv": ("temperature", ("canal",)),
    "sondes_etages.csv": ("etage", ("etage",)),
    "precipitations.csv": ("pluie", ()),
    "meteo_complement.csv": ("meteo", ()),
}


def configuration():
    url = os.environ.get("INFLUX_URL", "").rstrip("/")
    if not url:
        return None
    return {
        "url": url,
        "db": os.environ.get("INFLUX_DB", "meteo"),
        "user": os.environ.get("INFLUX_USER", "recepteur"),
        "password": os.environ.get("INFLUX_PASSWORD", ""),
    }


def _echapper(texte):
    return (
        str(texte)
        .replace("\\", "\\\\")
        .replace(",", "\\,")
        .replace("=", "\\=")
        .replace(" ", "\\ ")
    )


def ligne(mesure, etiquettes, champs, instant):
    """Construit une ligne au format line protocol ; None si aucun champ."""
    valeurs = []
    for nom, valeur in champs.items():
        if valeur in ("", None):
            continue
        try:
            nombre = float(valeur)
        except (TypeError, ValueError):
            continue
        if math.isfinite(nombre):
            # Toujours ecrire un flottant pour garder un type de champ constant
            valeurs.append(f"{_echapper(nom)}={nombre!r}")
    if not valeurs:
        return None
    tags = "".join(
        f",{_echapper(cle)}={_echapper(val)}"
        for cle, val in etiquettes.items()
        if val not in ("", None)
    )
    if isinstance(instant, str):
        instant = datetime.fromisoformat(instant)
    horodatage = int(instant.timestamp())
    return f"{_echapper(mesure)}{tags} {','.join(valeurs)} {horodatage}"


def ligne_depuis_csv(fichier, enregistrement):
    """Convertit une ligne CSV (dict) du recepteur en line protocol."""
    mesure, colonnes_tags = SCHEMA[fichier]
    instant = enregistrement.get("date_utc", "")
    if not instant:
        return None
    etiquettes = {col: enregistrement.get(col, "") for col in colonnes_tags}
    champs = {
        col: val
        for col, val in enregistrement.items()
        if col != "date_utc" and col not in colonnes_tags
    }
    return ligne(mesure, etiquettes, champs, instant)


def ecrire(lignes, config, delai=3):
    """Envoie un lot de lignes ; leve une exception en cas d'echec."""
    lignes = [l for l in lignes if l]
    if not lignes or config is None:
        return 0
    parametres = urllib.parse.urlencode({"db": config["db"], "precision": "s"})
    requete = urllib.request.Request(
        f"{config['url']}/write?{parametres}",
        data="\n".join(lignes).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": "Basic " + base64.b64encode(
                f"{config['user']}:{config['password']}".encode("utf-8")
            ).decode("ascii"),
            "Content-Type": "text/plain; charset=utf-8",
        },
    )
    try:
        with urllib.request.urlopen(requete, timeout=delai) as reponse:
            reponse.read()
    except urllib.error.HTTPError as erreur:
        detail = erreur.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"InfluxDB a repondu {erreur.code} : {detail}") from None
    return len(lignes)
