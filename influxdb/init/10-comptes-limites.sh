#!/bin/sh
# Execute une seule fois, lors de l'initialisation du volume InfluxDB.
# Cree la correspondance base v1 -> bucket et deux comptes a droits limites :
#   - recepteur : ecriture seule sur le bucket meteo ;
#   - grafana   : lecture seule sur le bucket meteo.
set -eu

: "${INFLUX_RECEPTEUR_PASSWORD:?mot de passe du compte recepteur manquant}"
: "${INFLUX_GRAFANA_PASSWORD:?mot de passe du compte grafana manquant}"

influx v1 dbrp create \
  --db meteo --rp autogen --default \
  --bucket-id "${DOCKER_INFLUXDB_INIT_BUCKET_ID}"

influx v1 auth create \
  --username recepteur --password "${INFLUX_RECEPTEUR_PASSWORD}" \
  --description "Recepteur Ecowitt (ecriture seule)" \
  --write-bucket "${DOCKER_INFLUXDB_INIT_BUCKET_ID}"

influx v1 auth create \
  --username grafana --password "${INFLUX_GRAFANA_PASSWORD}" \
  --description "Grafana (lecture seule)" \
  --read-bucket "${DOCKER_INFLUXDB_INIT_BUCKET_ID}"

echo "Comptes recepteur (ecriture) et grafana (lecture) crees."
