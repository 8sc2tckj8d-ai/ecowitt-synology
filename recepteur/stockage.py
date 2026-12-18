"""Organisation des CSV par mois et archivage automatique.

Disposition dans le dossier de donnees :

    mensuel/temperatures_2026-12.csv     mois en cours (et mois non encore archives)
    archives/2026-11.zip                 un zip par mois termine, verifie avant
                                         suppression des CSV du mois
    migration/temperatures.csv           anciens fichiers uniques, conserves
                                         apres leur repartition par mois
    temperatures_sync.csv                copie du mois en cours, faite par la
                                         tache planifiee DSM (hors recepteur)

Le mois est celui de la date UTC, comme la colonne date_utc : une ligne
n'appartient qu'a un seul fichier, sans ambiguite au passage du mois.
"""

import csv
import io
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

NOMS = ("temperatures", "precipitations", "meteo_complement", "sondes_etages")
MOTIF_MENSUEL = re.compile(r"^(?P<nom>[a-z_]+)_(?P<mois>\d{4}-\d{2})\.csv$")


def mois_de(instant):
    """AAAA-MM (UTC) d'une date ISO ou d'un datetime."""
    if isinstance(instant, str):
        instant = datetime.fromisoformat(instant)
    return instant.astimezone(timezone.utc).strftime("%Y-%m")


def mois_courant():
    return datetime.now(timezone.utc).strftime("%Y-%m")


def chemin_mensuel(dossier, nom, mois):
    return Path(dossier) / "mensuel" / f"{nom}_{mois}.csv"


def _lire(chemin):
    with Path(chemin).open(encoding="utf-8", newline="") as entree:
        lignes = list(csv.reader(entree, delimiter=";"))
    return (lignes[0], lignes[1:]) if lignes else (None, [])


def _ajouter(chemin, entete, lignes):
    chemin.parent.mkdir(parents=True, exist_ok=True)
    nouveau = not chemin.exists() or chemin.stat().st_size == 0
    with chemin.open("a", encoding="utf-8", newline="") as sortie:
        writer = csv.writer(sortie, delimiter=";")
        if nouveau:
            writer.writerow(entete)
        writer.writerows(lignes)


def migrer_anciens(dossier):
    """Repartit les anciens fichiers uniques (temperatures.csv...) par mois.

    Chaque ancien fichier est ensuite deplace dans migration/ (jamais supprime).
    Renvoie la liste des messages a journaliser.
    """
    dossier = Path(dossier)
    messages = []
    for nom in NOMS:
        ancien = dossier / f"{nom}.csv"
        if not ancien.exists():
            continue
        entete, lignes = _lire(ancien)
        par_mois = {}
        for ligne in lignes:
            if not ligne:
                continue
            par_mois.setdefault(mois_de(ligne[0]), []).append(ligne)
        for mois, contenu in sorted(par_mois.items()):
            _ajouter(chemin_mensuel(dossier, nom, mois), entete, contenu)
        reparties = sum(len(c) for c in par_mois.values())
        if reparties != sum(1 for l in lignes if l):
            raise RuntimeError(f"migration de {ancien.name} incoherente")
        cible = dossier / "migration" / ancien.name
        cible.parent.mkdir(exist_ok=True)
        if cible.exists():
            cible = cible.with_name(f"{nom}_{datetime.now():%Y%m%d%H%M%S}.csv")
        os.replace(ancien, cible)
        messages.append(
            f"Migration : {ancien.name} reparti en {len(par_mois)} fichier(s) "
            f"mensuel(s) ({reparties} lignes), original deplace dans migration/"
        )
    return messages


def archiver_mois_passes(dossier, mois_actuel=None):
    """Zippe les CSV mensuels des mois termines, puis les supprime.

    Le zip est ecrit sous un nom provisoire, relu et compare octet par octet
    aux CSV avant d'etre renomme ; les CSV ne sont supprimes qu'ensuite.
    Renvoie la liste des messages a journaliser.
    """
    dossier = Path(dossier)
    mois_actuel = mois_actuel or mois_courant()
    mensuel = dossier / "mensuel"
    if not mensuel.is_dir():
        return []
    a_archiver = {}
    for chemin in mensuel.iterdir():
        correspondance = MOTIF_MENSUEL.match(chemin.name)
        if correspondance and correspondance["mois"] < mois_actuel:
            a_archiver.setdefault(correspondance["mois"], []).append(chemin)

    messages = []
    archives = dossier / "archives"
    for mois, fichiers in sorted(a_archiver.items()):
        archives.mkdir(exist_ok=True)
        cible = archives / f"{mois}.zip"
        rang = 2
        while cible.exists():  # archive deja faite : ne jamais l'ecraser
            cible = archives / f"{mois}-{rang}.zip"
            rang += 1
        provisoire = cible.with_suffix(".zip.tmp")
        with zipfile.ZipFile(provisoire, "w", zipfile.ZIP_DEFLATED) as zip_sortie:
            for chemin in sorted(fichiers):
                zip_sortie.write(chemin, chemin.name)
        with zipfile.ZipFile(provisoire) as zip_lu:
            if zip_lu.testzip() is not None:
                raise RuntimeError(f"archive {provisoire.name} corrompue")
            for chemin in fichiers:
                if zip_lu.read(chemin.name) != chemin.read_bytes():
                    raise RuntimeError(f"archive {provisoire.name} differente de {chemin.name}")
        os.replace(provisoire, cible)
        for chemin in fichiers:
            chemin.unlink()
        messages.append(f"Archivage : {len(fichiers)} fichier(s) de {mois} -> archives/{cible.name}")
    return messages


def sources_csv(dossier):
    """Enumere (nom_schema, nom_source, flux texte) pour l'import dans InfluxDB.

    Couvre les anciens fichiers uniques, les CSV mensuels et les archives zip.
    Le dossier migration/ est ignore (memes lignes que les fichiers mensuels).
    """
    dossier = Path(dossier)
    for nom in NOMS:
        ancien = dossier / f"{nom}.csv"
        if ancien.exists():
            yield f"{nom}.csv", ancien.name, lambda c=ancien: c.open(encoding="utf-8", newline="")
    for chemin in sorted((dossier / "mensuel").glob("*.csv")):
        correspondance = MOTIF_MENSUEL.match(chemin.name)
        if correspondance and correspondance["nom"] in NOMS:
            yield f"{correspondance['nom']}.csv", f"mensuel/{chemin.name}", \
                lambda c=chemin: c.open(encoding="utf-8", newline="")
    for archive in sorted((dossier / "archives").glob("*.zip")):
        with zipfile.ZipFile(archive) as zip_lu:
            membres = zip_lu.namelist()
        for membre in sorted(membres):
            correspondance = MOTIF_MENSUEL.match(membre)
            if correspondance and correspondance["nom"] in NOMS:
                def ouvrir(a=archive, m=membre):
                    with zipfile.ZipFile(a) as zip_lu:
                        return io.StringIO(zip_lu.read(m).decode("utf-8"), newline="")
                yield f"{correspondance['nom']}.csv", f"archives/{archive.name}:{membre}", ouvrir
