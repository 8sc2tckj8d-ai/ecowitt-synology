# CSV mensuels et archivage

Le récepteur range les mesures **par mois** au lieu de faire grossir
indéfiniment quatre fichiers. Une tâche DSM facultative tient à jour des
copies à nom fixe (`*_sync.csv`) du mois en cours, pratiques pour une
synchronisation vers un tableur ou un stockage externe.

## 1. Organisation du dossier `donnees/`

```
donnees/
├── mensuel/
│   ├── temperatures_2026-12.csv      mois en cours, écrit par le récepteur
│   ├── precipitations_2026-12.csv
│   ├── meteo_complement_2026-12.csv
│   └── sondes_etages_2026-12.csv
├── archives/
│   └── 2026-11.zip                   les 4 CSV d'un mois terminé
├── migration/
│   └── temperatures.csv …            anciens fichiers uniques (voir § 3)
├── temperatures_sync.csv …           copies du mois en cours (tâche DSM facultative)
```

- Le mois est celui de la **date UTC** (colonne `date_utc`). Le passage au
  mois suivant a donc lieu le 1er à 1 h (heure d'hiver) ou 2 h (heure d'été) à Paris.
- Colonnes : identiques d'un mois à l'autre, en-tête dans chaque fichier.

## 2. Ce qui se passe chaque mois, sans intervention

1. À la première mesure du nouveau mois, le récepteur crée les 4 nouveaux
   fichiers `mensuel/*_AAAA-MM.csv`.
2. Au même moment, il **archive le mois terminé** :
   - il écrit `archives/AAAA-MM.zip` sous un nom provisoire ;
   - il relit le zip et le compare octet par octet aux CSV ;
   - il ne supprime les CSV du mois qu'une fois la comparaison réussie.
   Une archive existante n'est jamais écrasée (un éventuel reliquat donne
   `AAAA-MM-2.zip`). En cas d'erreur, rien n'est supprimé ; un nouvel essai
   a lieu au redémarrage suivant. Le journal du conteneur indique
   « Archivage : … » ou l'erreur rencontrée.
3. Si la tâche planifiée DSM facultative est en place (toutes les 5 min),
   elle copie les fichiers du mois en cours vers `*_sync.csv`. Pendant les premières minutes du mois, tant que
   le nouveau fichier n'existe pas, la copie précédente est conservée.

Si le dossier `donnees/` est synchronisé vers un service externe (par
exemple par **Cloud Sync**) :

- les `*_sync.csv` ne contiennent plus que le **mois en cours** ; le
  1er du mois, ils repartent d'un fichier court ;
- les archives `AAAA-MM.zip` sont envoyées une fois, ce qui donne une copie
  hors site de chaque mois terminé ;
- selon le sens et le filtre de synchronisation, les fichiers de `mensuel/`
  peuvent aussi être envoyés. Pour l'éviter, exclure le sous-dossier
  `mensuel` dans les paramètres de la tâche Cloud Sync.

Les mesures météo d'une station privée renseignent indirectement sur une
localisation : choisissez un service et un partage adaptés.

## 3. Tâche de copie `*_sync.csv` (facultative)

Panneau de configuration > Planificateur de tâches > Créer > Tâche planifiée >
**Script défini par l'utilisateur** :

- Tâche : `ecowitt - Synchronisation CSV` ; utilisateur : `root` (ou un
  compte ayant les droits sur le dossier) ;
- Planification : quotidienne, répétée toutes les 5 minutes ;
- Script : contenu de [`outils/synchro_csv_dsm.sh`](../../outils/synchro_csv_dsm.sh),
  en adaptant la variable `DIR` au chemin de votre dossier `donnees/`.

Après le premier passage, chaque `*_sync.csv` a la même taille que le fichier
mensuel correspondant.

### Reprise d'anciens fichiers uniques

Si `donnees/` contient, au démarrage du récepteur, d'anciens fichiers uniques
(`temperatures.csv`, `precipitations.csv`, `meteo_complement.csv`,
`sondes_etages.csv`) au même format, ils sont répartis par mois et les
originaux déplacés dans `migration/`. Le journal affiche, pour chaque fichier :
`Migration : temperatures.csv reparti en 1 fichier(s) mensuel(s) (… lignes), original deplace dans migration/`.
Sauvegarder `donnees/` avant ; le dossier `migration/` peut être supprimé une
fois les contrôles faits.

## 4. Réimporter dans InfluxDB

`import_csv.py` lit les fichiers de `mensuel/`, le contenu des archives zip
et, s'ils sont encore présents, les anciens fichiers uniques. Les commandes
sont inchangées (voir [exploitation.md](exploitation.md), § 1).

## 5. Volume

Ordre de grandeur observé : une dizaine de Mo de CSV par mois avec un envoi
par minute et quelques capteurs, soit 1 à 2 Mo par mois une fois zippés.
L'archivage ne vise pas la place disque, négligeable sur un NAS, mais des
fichiers de taille stable pour la synchronisation et les tableurs.
