# Station météo Ecowitt sur NAS Synology

Collecte locale des mesures d'une station météo **Ecowitt** sur un NAS
**Synology** (DSM 7.2 ou ultérieur, Container Manager), archivage en CSV
mensuels, base **InfluxDB** et tableau de bord **Grafana** en français.
Le tout reste sur le réseau local, sans service cloud ni port ouvert sur la box.

*Self-hosted Ecowitt weather station logger for Synology NAS (Docker Compose:
Python receiver, monthly CSV files, InfluxDB 2.7, Grafana dashboard).
Documentation in French.*

> **Fourni tel quel, sans support ni maintenance garantie.**
> Ce dépôt est partagé à titre d'exemple. L'auteur ne répond pas aux questions,
> ne traite pas les demandes et n'examine pas les contributions. Les tickets
> (Issues) sont fermés. Les utilisateurs peuvent s'entraider dans l'onglet
> **Discussions**, sans garantie de réponse. Pour adapter le projet, créez
> votre propre copie (fork). Lisez et comprenez chaque étape avant de
> l'appliquer à votre NAS : vous restez seul responsable de votre installation
> et de vos données.

## Contenu

| Élément | Rôle |
|---|---|
| `recepteur/` | Récepteur HTTP Python (sans dépendance externe) : reçoit les envois de la passerelle Ecowitt (protocole « Ecowitt », `POST /ecowitt`, port 8787) et les enregistre dans quatre séries de CSV mensuels ; les mois terminés sont zippés et vérifiés. Copie facultative dans InfluxDB. |
| `compose.yaml` | Projet Container Manager / Docker Compose à trois conteneurs : récepteur, InfluxDB 2.7 (non exposé), Grafana 12.4 (port 3000, réseau local). |
| `influxdb/`, `grafana/` | Initialisation des comptes à droits minimaux, source de données et tableau de bord « Station météo Ecowitt » préconfigurés. |
| `config/*.env.exemple` | Modèles des fichiers de secrets (les vrais fichiers ne sont jamais versionnés). |
| `outils/` | Génération des secrets, génération du tableau de bord, script facultatif de copie des CSV pour une synchronisation. |
| `tests/` | Tests unitaires : `python3 -m unittest discover -s tests`. |

## Documentation (en français)

- Station météo : [architecture et sécurité](docs/meteo/README.md),
  [déploiement pas à pas sur DSM](docs/meteo/deploiement-dsm.md),
  [exploitation](docs/meteo/exploitation.md),
  [CSV mensuels](docs/meteo/csv-mensuels.md).
- Facultatif : [accès distant sécurisé au NAS avec Tailscale](docs/vpn/README.md),
  sans ouverture de port.

## Démarrage rapide

1. Copier le contenu du dépôt dans un dossier du NAS, par exemple
   `/volume1/docker/ecowitt`.
2. Créer les secrets : `sh outils/generer_secrets.sh` (en SSH, dans ce dossier).
3. Container Manager > Projet > Créer, à partir du `compose.yaml` existant.
4. Dans l'application Ecowitt ou WS View Plus, configurer un serveur
   personnalisé : protocole Ecowitt, adresse IP du NAS, port 8787, chemin `/ecowitt`.
5. Ouvrir Grafana sur `http://<ip-du-nas>:3000`.

Le détail, les vérifications et les précautions de sécurité sont dans
[le guide de déploiement](docs/meteo/deploiement-dsm.md).

## Sécurité, en bref

- Ne publiez **jamais** les ports 3000, 8787 ou 8086 sur Internet (ni
  redirection de port, ni QuickConnect, ni proxy inverse).
- Les fichiers `config/*.env` et le dossier `donnees/` sont exclus du
  versionnement par `.gitignore` : ne les ajoutez pas à votre copie publique.
- Toutes les adresses, noms et identifiants de la documentation sont des
  **exemples** à remplacer par les vôtres.

## Licence

[MIT](LICENSE). Ecowitt, Synology, InfluxDB, Grafana et Tailscale sont des
marques de leurs propriétaires respectifs ; ce projet n'est affilié à aucun
d'eux.
