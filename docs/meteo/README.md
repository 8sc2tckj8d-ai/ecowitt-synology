# Station météo Ecowitt : collecte, stockage et tableaux de bord

Ce dossier documente la collecte des données d'une station météo Ecowitt
sur un NAS Synology (DSM 7.2 ou ultérieur, Container Manager) : un récepteur
qui enregistre les envois de la passerelle en CSV, une base de séries
temporelles et des tableaux de bord consultables depuis le réseau local.

> Fourni tel quel, sans support ni maintenance garantie (voir le
> [README principal](../../README.md)). Les noms, adresses et chemins cités
> sont des exemples.

| Document | Contenu |
|---|---|
| [README.md](README.md) | Architecture, choix techniques, sécurité (ce document) |
| [deploiement-dsm.md](deploiement-dsm.md) | Procédure pas à pas sur DSM / Container Manager |
| [exploitation.md](exploitation.md) | Import de l'historique, sauvegarde, mises à jour, dépannage, retour arrière |
| [csv-mensuels.md](csv-mensuels.md) | CSV par mois, archivage zip automatique, synchronisation facultative |

## 1. Architecture

```
Passerelle Ecowitt ──POST /ecowitt (port 8787)──► recepteur (Python)
                                                     │
                                ┌────────────────────┴──────────────────┐
                                ▼                                       ▼
                    donnees/mensuel (référence)            InfluxDB 2.7 (réseau interne)
                                                                        │ lecture seule
                                                                        ▼
                                          Navigateur (LAN) ──► Grafana 12.4 (port 3000)
```

Trois conteneurs, décrits dans [`compose.yaml`](../../compose.yaml) :

| Service | Image | Rôle | Port publié |
|---|---|---|---|
| `recepteur` | `python:3.13-alpine` | Reçoit les mesures, écrit les 4 CSV et les copie dans InfluxDB | 8787 (LAN) |
| `influxdb` | `influxdb:2.7.12-alpine` | Stocke les séries temporelles, sans limite de durée | aucun |
| `grafana` | `grafana/grafana-oss:12.4.3` | Tableau de bord « Station météo Ecowitt » préconfiguré | 3000 (LAN) |

Le récepteur ([`recepteur/recepteur.py`](../../recepteur/recepteur.py))
n'utilise que la bibliothèque standard de Python. Il convertit les unités
impériales envoyées par la passerelle (°F, pouces) en unités métriques
(°C, mm, hPa) et écrit quatre séries de CSV :

| Série | Contenu |
|---|---|
| `temperatures` | Une ligne par canal de température : `tempf` (extérieur), `tempinf` (console), `tempNf` (capteurs WH31 / WN31…), `tf_chN` (sondes sol ou eau) |
| `sondes_etages` | Température et humidité des canaux 1 et 2 (`etage` = `1`, `2`) et de l'extérieur (`etage` = `exterieur`) |
| `precipitations` | Intensité et cumuls de pluie (épisode, heure, jour, semaine, mois, année, total) |
| `meteo_complement` | Pression relative et absolue, rayonnement solaire, CO₂ |

Le vent n'est pas collecté dans cette version ; il peut être ajouté sur le
modèle des autres séries.
Les noms « étage 1 / étage 2 » désignent simplement les canaux 1 et 2 :
adaptez-les à votre installation dans le récepteur et le tableau de bord.

### Principe de robustesse

- **Les CSV restent la source de référence.** Si InfluxDB est arrêté ou en
  panne, le récepteur continue d'écrire les CSV et signale l'incident une seule
  fois dans son journal (« InfluxDB indisponible… », puis « InfluxDB de nouveau
  disponible »).
- **InfluxDB est reconstructible.** Le script
  [`recepteur/import_csv.py`](../../recepteur/import_csv.py) recharge tout ou
  partie des CSV. Il est rejouable sans créer de doublon : un point de même
  mesure et même horodatage remplace le précédent.

### Modèle de données dans InfluxDB

Base (compatibilité v1) `meteo`, associée au bucket `meteo` de l'organisation `maison`.

| Mesure | Étiquette | Champs | Série CSV d'origine (`mensuel/<série>_AAAA-MM.csv`) |
|---|---|---|---|
| `temperature` | `canal` (tempf, tempinf, temp1f, tf_ch1…) | `temperature_c` | temperatures |
| `etage` | `etage` (1, 2, exterieur) | `temperature_c`, `humidite_pct` | sondes_etages |
| `pluie` | — | `intensite_mm_h`, `episode_mm`, `horaire_mm`, `journalier_mm`, `hebdomadaire_mm`, `mensuel_mm`, `annuel_mm`, `total_mm` | precipitations |
| `meteo` | — | `pression_relative_hpa`, `pression_absolue_hpa`, `rayonnement_solaire_w_m2`, `co2_ppm` | meteo_complement |

Correspondance des canaux affichée dans Grafana : `tempf` = Extérieur,
`tempinf` = Intérieur (console), `tempNf` = Canal N, `tf_chN` = Sonde sol/eau N.

### Tableau de bord fourni

« Station météo Ecowitt » (dossier Meteo, page d'accueil de Grafana) :

- **Maintenant** : dernières températures par canal, température et humidité
  des étages, humidité extérieure, pluie du jour, pression relative ;
- **Évolution** : courbes des températures, humidité des étages, pression,
  humidité extérieure, intensité de pluie, rayonnement solaire, CO₂ (seuils indicatifs 1 000 et
  1 500 ppm) ;
- **Synthèses journalières** (jours civils en heure de Paris) : minimum,
  maximum et moyenne de la température extérieure, cumul de pluie par jour,
  cumul et extrêmes sur la période choisie.

Le tableau est fourni en lecture seule (fichier versionné
[`grafana/tableaux/meteo.json`](../../grafana/tableaux/meteo.json), généré par
[`outils/generer_tableau.py`](../../outils/generer_tableau.py)). Pour l'adapter,
le plus simple est de l'enregistrer sous un autre nom dans Grafana (« Save as »)
et de modifier la copie.

## 2. Choix techniques

| Option | Décision | Motif |
|---|---|---|
| InfluxDB 2.7 + Grafana | **Retenue** | Couple standard pour les séries météo ; requêtes temporelles natives (agrégats par jour en heure locale) ; documentation abondante ; ressources modestes. |
| InfluxDB 3 Core | Écartée pour l'instant | Pas d'interface d'administration intégrée, modèle d'exploitation différent et plus récent ; aucun gain pour quelques centaines de milliers de points par an. |
| Grafana lisant directement les CSV | Écartée | Lecture complète des fichiers à chaque affichage, pas d'agrégats fiables sur plusieurs années. |
| SQLite + greffon Grafana | Écartée | Greffon communautaire, maintenance moins assurée. |
| Telegraf entre passerelle et base | Écartée | Remplacerait le récepteur existant et ses CSV, sans bénéfice pour ce volume. |

Versions figées (pas d'étiquette `latest`) pour que toute mise à jour soit un
acte volontaire, documenté et réversible.

**Ressources mesurées lors des tests** (8 jours de données simulées, ~100 000 points) :
Grafana ≈ 110 Mo, InfluxDB ≈ 75 Mo, récepteur ≈ 16 Mo de RAM. Des plafonds sont
fixés dans `compose.yaml` (512 Mo, 1 Go, 128 Mo). Images à télécharger :
environ 1,5 Go au total, dont 1,15 Go pour Grafana. Les images existent pour
les processeurs x86_64 et ARM64 ; Container Manager n'est toutefois proposé
que sur une partie des modèles Synology (vérifier la compatibilité du vôtre).

## 3. Sécurité

Objectif : données consultables **uniquement depuis le réseau local**, sans
exposition sur Internet, avec des droits limités au strict nécessaire.

| Mesure | Mise en œuvre |
|---|---|
| InfluxDB non exposé | Aucun port publié : seul le réseau interne du projet y accède. |
| Comptes à droits minimaux | Le récepteur n'a que l'**écriture** sur le bucket ; Grafana n'a que la **lecture** (vérifié en test : écriture refusée pour Grafana, lecture refusée pour le récepteur). Le compte administrateur InfluxDB n'est utilisé par aucun service. |
| Secrets hors du dépôt | Mots de passe dans `config/*.env` (droits 600), exclus par `.gitignore`, un fichier par service : chaque conteneur ne reçoit que les secrets qui le concernent. |
| Grafana fermé | Pas d'accès anonyme, pas d'inscription libre, pas de création d'organisation, cookies `SameSite=strict`, Gravatar, télémétrie, fil d'actualités et installation automatique de greffons désactivés. |
| Pas d'exposition Internet | Ne créer **aucune** redirection de port sur la box, **aucune** règle QuickConnect ni proxy inverse DSM vers 3000, 8787 ou 8086. L'accès à distance passe par un VPN (voir [docs/vpn](../vpn/README.md)). |
| Pare-feu DSM | Règles limitant 3000 et 8787 au sous-réseau local (voir [deploiement-dsm.md](deploiement-dsm.md), étape 7). |
| Journaux bornés | Rotation des journaux Docker (3 × 5 Mo par conteneur). |

Points de vigilance, non traités ici :

- Grafana et le récepteur sont servis en **HTTP** sur le LAN : les mots de
  passe Grafana circulent en clair sur le réseau domestique. Acceptable sur un
  réseau privé de confiance ; à reconsidérer si le réseau est partagé (Wi-Fi
  invités, objets connectés non maîtrisés).
- Le protocole Ecowitt ne prévoit **aucune authentification** : tout appareil du
  LAN peut envoyer des mesures au port 8787. La règle de pare-feu peut le
  restreindre à l'adresse IP de la passerelle (option décrite à l'étape 7).
- Si vous publiez votre propre copie de ce projet, n'y ajoutez ni
  `config/*.env`, ni le dossier `donnees/`, ni des noms de capteurs ou de
  pièces qui renseigneraient sur votre domicile.
