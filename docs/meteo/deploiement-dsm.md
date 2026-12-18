# Déploiement sur DSM / Container Manager — pas à pas

Durée estimée : 30 à 45 minutes, téléchargement des images compris.

Les intitulés DSM sont donnés pour DSM 7.2 en français. Ils peuvent varier
légèrement selon la version de Container Manager : les points à confirmer à
l'écran sont signalés par « (à vérifier) ».

Conventions (exemples, à remplacer par vos valeurs) :

| Notation | Signification |
|---|---|
| `/volume1/docker/ecowitt` | Dossier du projet sur le NAS |
| `ecowitt` | Nom du projet dans Container Manager |
| `192.168.1.10` ou `<ip-du-nas>` | Adresse IP locale du NAS |
| `192.168.1.0/255.255.255.0` | Sous-réseau du réseau local |

> Fourni tel quel, sans support. Lisez chaque étape avant de l'exécuter.

---

## Étape 0 — Prérequis

- [ ] DSM 7.2 ou ultérieur, **Container Manager** installé et à jour (Centre de paquets).
- [ ] Une passerelle ou console Ecowitt capable d'envoyer vers un serveur
      personnalisé (« Customized ») au protocole Ecowitt (GW1100, GW2000,
      HP2550, WS2910… à vérifier pour votre modèle), configurable avec
      l'application Ecowitt ou WS View Plus.
- [ ] Une **adresse IP fixe** pour le NAS (réservation DHCP sur la box ou
      adresse statique dans DSM), sinon la passerelle perdra le serveur.
- [ ] Les ports **3000** et **8787** ne sont pas déjà utilisés sur le NAS
      (sinon, changer la partie gauche, par ex. `"3001:3000"`, dans `compose.yaml`).
- [ ] Un gestionnaire de mots de passe pour conserver le mot de passe administrateur Grafana.
- [ ] Facultatif mais recommandé : accès SSH au NAS (Panneau de configuration >
      Terminal & SNMP > Activer le service SSH). Les étapes ont une variante sans SSH.

## Étape 1 — Créer le dossier du projet

File Station > dossier partagé `docker` (le créer s'il n'existe pas) >
**Créer un dossier** `ecowitt`.

## Étape 2 — Copier les fichiers du dépôt

1. Sur GitHub, bouton **Code > Download ZIP**, puis décompresser sur l'ordinateur.
2. Copier dans `/volume1/docker/ecowitt` par File Station (**Charger**) :

   ```
   compose.yaml
   recepteur/
   influxdb/
   grafana/
   config/        (contient les modèles *.env.exemple)
   outils/
   ```

Résultat attendu :

```
compose.yaml  config/  grafana/  influxdb/  outils/  recepteur/
```

Le dossier `donnees/` sera créé automatiquement au premier démarrage.

## Étape 3 — Créer les secrets

Trois fichiers sont nécessaires dans `config/` : `influxdb.env`,
`recepteur.env`, `grafana.env`. Ils ne doivent jamais être publiés, versionnés
ni envoyés par courriel.

**Variante A — en SSH (recommandée)**

```sh
ssh <utilisateur-admin>@<ip-du-nas>
cd /volume1/docker/ecowitt
sudo sh outils/generer_secrets.sh
```

Le script crée les trois fichiers avec des mots de passe aléatoires de 32
caractères, droits 600, et affiche **une seule fois** le mot de passe
administrateur Grafana : le copier dans le gestionnaire de mots de passe. Il
refuse de s'exécuter si les fichiers existent déjà.

**Variante B — sans SSH, depuis un ordinateur macOS ou Linux**

Dans un terminal, depuis le dossier décompressé : `sh outils/generer_secrets.sh`,
puis copier les trois fichiers `config/*.env` dans `config/` sur le NAS par
File Station. Supprimer ensuite les copies locales (et vider la corbeille), y
compris d'un éventuel dossier synchronisé avec un service cloud.

**Variante C — à la main**

Pour chaque `config/xxx.env.exemple`, créer une copie nommée `config/xxx.env`
et remplacer chaque `a-remplacer` par un mot de passe long et aléatoire (généré
par le gestionnaire de mots de passe, sans espace ni caractère `$`, `"`, `'`).
Respecter les correspondances :

| Valeur | Doit être identique dans |
|---|---|
| `INFLUX_RECEPTEUR_PASSWORD` (influxdb.env) | `INFLUX_PASSWORD` (recepteur.env) |
| `INFLUX_GRAFANA_PASSWORD` (influxdb.env) | `INFLUX_GRAFANA_PASSWORD` (grafana.env) |

> Les mots de passe InfluxDB ne sont lus **qu'au premier démarrage**. Les
> modifier ensuite dans les fichiers ne change rien : voir
> [exploitation.md](exploitation.md), « Changer un mot de passe ».

## Étape 4 — Créer le projet dans Container Manager

1. Container Manager > **Projet** > **Créer**.
2. Nom du projet : `ecowitt` ; chemin : `/docker/ecowitt` ; source :
   « Utiliser le fichier compose.yaml existant » (intitulé à vérifier).
3. Terminer l'assistant **sans** configurer de portail Web Station.
4. Container Manager télécharge les images (environ 1,5 Go), puis crée et
   démarre les trois conteneurs.

Variante SSH, équivalente :

```sh
cd /volume1/docker/ecowitt
sudo docker compose -p ecowitt up -d
```

> Utiliser toujours le même nom de projet (`-p`) que dans Container Manager,
> sinon Docker créerait un second projet en parallèle, en conflit sur les ports.

**Si vous aviez déjà un collecteur Ecowitt** sur le port 8787 : l'arrêter
d'abord. Le récepteur sait reprendre d'anciens fichiers uniques
`temperatures.csv`, `precipitations.csv`, `meteo_complement.csv` et
`sondes_etages.csv` placés dans `donnees/` (même format de colonnes) : il les
répartit par mois au démarrage (voir [csv-mensuels.md](csv-mensuels.md), § 3).
Sauvegardez-les avant.

## Étape 5 — Vérifier le démarrage

Container Manager > **Conteneur** : les trois conteneurs doivent être « En
cours d'exécution », `influxdb` avec l'état « sain » (healthy) après environ 30 s.

Contrôler les journaux (conteneur > **Détails > Journal**) :

| Conteneur | Message attendu |
|---|---|
| `…-influxdb-1` | `Comptes recepteur (ecriture) et grafana (lecture) crees.` (premier démarrage seulement). Des lignes `error="authorization not found"` juste avant sont normales. |
| `…-recepteur-1` | `Recepteur Ecowitt pret sur le port 8787` et `Copie InfluxDB : http://influxdb:8086`, **sans** message « InfluxDB indisponible ». |
| `…-grafana-1` | `HTTP Server Listen` ; des erreurs sur `grafana.com` sont sans gravité si le NAS n'a pas accès à Internet. |

## Étape 6 — Configurer la passerelle Ecowitt

Dans l'application **Ecowitt** ou **WS View Plus** (intitulés variables selon
le modèle et la version) : appareil > **Weather Services** (ou
« Customized ») :

| Paramètre | Valeur |
|---|---|
| Customized | Enable |
| Protocol Type | **Ecowitt** |
| Server IP / Hostname | adresse IP locale du NAS, par ex. `192.168.1.10` |
| Path | `/ecowitt` |
| Port | `8787` |
| Upload Interval | 60 s par exemple |

Enregistrer. Après un intervalle, le journal du conteneur récepteur affiche
une ligne par envoi et le dossier `donnees/mensuel/` contient les quatre
fichiers du mois.

## Étape 7 — Importer un historique CSV (facultatif)

Si vous disposez déjà de CSV au format du récepteur (reprise d'une ancienne
installation), les recharger dans InfluxDB. Le nom du conteneur récepteur est
visible dans Container Manager > Conteneur (par exemple `ecowitt-recepteur-1`).

**Variante SSH**

```sh
sudo docker exec ecowitt-recepteur-1 python /app/import_csv.py --essai   # contrôle à blanc
sudo docker exec ecowitt-recepteur-1 python /app/import_csv.py           # import réel
```

**Variante sans SSH** : Panneau de configuration > **Planificateur de tâches** >
Créer > Tâche déclenchée > **Script défini par l'utilisateur** ; utilisateur
`root` ; événement « Démarrage » mais **désactivée** ; script :

```sh
docker exec ecowitt-recepteur-1 python /app/import_csv.py
```

Puis sélectionner la tâche > **Exécuter**. Le résultat apparaît dans
« Action > Afficher le résultat » (à vérifier selon la version) ou dans le
courriel de résultat s'il est configuré. Supprimer la tâche ensuite.

Résultat attendu (exemple) :

```
temperatures.csv : 57606 points importes, 0 lignes ignorees
sondes_etages.csv : 23042 points importes, 0 lignes ignorees
precipitations.csv : 11522 points importes, 0 lignes ignorees
meteo_complement.csv : 11522 points importes, 0 lignes ignorees
Total : 103692 points importes, 0 lignes ignorees, 0.9 s
```

Relancer l'import est sans risque (pas de doublon).

## Étape 8 — Restreindre l'accès au réseau local (pare-feu DSM)

Panneau de configuration > **Sécurité > Pare-feu** > cocher « Activer le
pare-feu » > profil > **Modifier les règles**. Ajouter, **dans cet ordre** :

| # | Ports | Source | Action |
|---|---|---|---|
| 1 | TCP 3000 | Sous-réseau local, ex. `192.168.1.0/255.255.255.0` | Autoriser |
| 2 | TCP 8787 | Sous-réseau local (ou seulement l'IP de la passerelle Ecowitt, plus strict) | Autoriser |
| 3 | TCP 3000, 8787 | Tous | Refuser |

Accès à distance par Tailscale ([docs/vpn](../vpn/README.md)) : pour
consulter Grafana à distance, ajouter avant la règle 3 une règle « TCP 3000,
source `100.64.0.0/255.192.0.0` (plage Tailscale), Autoriser ».

Ne pas modifier les règles existantes de DSM (5000/5001, SMB, etc.). Si le
pare-feu n'était pas activé jusqu'ici, vérifier d'abord que la règle de
**refus par défaut** ne coupe pas l'accès à DSM lui-même ; en cas de doute,
laisser l'action par défaut sur « Autoriser » et ne garder que les trois règles
ci-dessus.

> Remarque technique : selon les versions, le pare-feu DSM ne filtre pas
> toujours le trafic redirigé vers les conteneurs Docker (à vérifier en testant
> l'accès depuis un appareil hors du sous-réseau autorisé). La protection
> principale reste l'**absence de redirection de port** sur la box.

Contrôle sur la box Internet : aucune redirection (NAT/PAT) ni « DMZ » vers le NAS.

## Étape 9 — Première connexion à Grafana

1. Depuis un ordinateur du réseau local : `http://<ip-du-nas>:3000`.
2. Identifiant `admin`, mot de passe : celui de `GF_SECURITY_ADMIN_PASSWORD`.
3. Le tableau **Station météo Ecowitt** s'ouvre comme page d'accueil. Choisir la
   période en haut à droite (ex. « 7 derniers jours », « Cette année »).
4. Recommandé : créer un compte personnel de consultation (Administration >
   Utilisateurs et accès > Utilisateurs > **Nouvel utilisateur**, rôle
   **Viewer**) et réserver `admin` à l'administration.

## Étape 10 — Recette

- [ ] Les valeurs « Maintenant » correspondent à l'affichage de la console Ecowitt (à quelques dixièmes près).
- [ ] Après quelques minutes, de nouveaux points apparaissent (rafraîchissement automatique toutes les minutes).
- [ ] `http://<ip-du-nas>:8086` **ne répond pas** (InfluxDB non exposé).
- [ ] Depuis un téléphone en 4G/5G (Wi-Fi coupé), `http://<ip-publique>:3000` **ne répond pas**.
- [ ] Le mot de passe administrateur Grafana est rangé dans le gestionnaire de mots de passe.
- [ ] Le dossier `donnees/` est inclus dans votre sauvegarde (Hyper Backup, instantanés…).

En cas d'anomalie : [exploitation.md](exploitation.md), sections « Dépannage » et « Retour arrière ».
