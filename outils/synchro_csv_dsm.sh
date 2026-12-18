#!/bin/sh
# Script FACULTATIF de la tache planifiee DSM « ecowitt - Synchronisation CSV »
# (Panneau de configuration > Planificateur de taches, toutes les 5 minutes).
# A coller dans « Parametres de tache > Script defini par l'utilisateur »,
# apres avoir adapte DIR au chemin de votre dossier donnees/.
#
# Copie les CSV du mois en cours (mois UTC, comme la colonne date_utc) vers des
# noms fixes *_sync.csv, pratiques pour une synchronisation (Cloud Sync, etc.)
# ou un tableur. Les mois termines sont dans archives/AAAA-MM.zip.
#
# Tant que le fichier du mois n'existe pas encore (premieres minutes du mois),
# la copie precedente est conservee.

DIR="/volume1/docker/ecowitt/donnees"
MOIS=$(date -u +%Y-%m)

for NOM in temperatures precipitations meteo_complement sondes_etages; do
  SOURCE="$DIR/mensuel/${NOM}_${MOIS}.csv"
  if [ -s "$SOURCE" ]; then
    cp -f "$SOURCE" "$DIR/${NOM}_sync.csv" || exit 1
  fi
done

ls -l "$DIR" "$DIR/mensuel"
