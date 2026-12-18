#!/bin/sh
# Genere les trois fichiers de secrets dans config/ avec des mots de passe
# aleatoires. A lancer une seule fois, depuis le dossier du projet (sur le NAS
# en SSH, ou sur un ordinateur macOS/Linux avant copie). Ne remplace jamais un fichier existant.
set -eu
cd "$(dirname "$0")/.."
umask 077

for f in recepteur influxdb grafana; do
  if [ -e "config/$f.env" ]; then
    echo "config/$f.env existe deja : abandon, rien n'a ete modifie." >&2
    exit 1
  fi
done

alea() { openssl rand -base64 33 | tr -d '/+=\n' | cut -c1-32; }

admin_influx=$(alea); recepteur=$(alea); lecteur=$(alea); admin_grafana=$(alea)

cat > config/influxdb.env <<FIN
DOCKER_INFLUXDB_INIT_USERNAME=admin
DOCKER_INFLUXDB_INIT_PASSWORD=$admin_influx
INFLUX_RECEPTEUR_PASSWORD=$recepteur
INFLUX_GRAFANA_PASSWORD=$lecteur
FIN

cat > config/recepteur.env <<FIN
INFLUX_PASSWORD=$recepteur
FIN

cat > config/grafana.env <<FIN
GF_SECURITY_ADMIN_USER=admin
GF_SECURITY_ADMIN_PASSWORD=$admin_grafana
INFLUX_GRAFANA_PASSWORD=$lecteur
FIN

echo "Secrets crees dans config/ (droits 600)."
echo "Mot de passe administrateur Grafana (a conserver dans un gestionnaire de mots de passe) :"
echo "  $admin_grafana"
