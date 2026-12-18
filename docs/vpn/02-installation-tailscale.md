# 2. Installation de Tailscale sur le NAS

> Tailscale recommande de **ne pas utiliser le paquet du Centre de paquets** Synology, qui n'est plus tenu à jour, mais le paquet officiel téléchargé sur son site.

## 2.1 Télécharger le paquet

1. Sur un ordinateur, ouvrir https://pkgs.tailscale.com/stable/#spks
2. Choisir la ligne **DSM 7.x** correspondant à l'architecture du processeur du NAS (Intel ou AMD : **x86_64** ; ARM : **armv8** ou autre, selon la fiche technique du modèle).
3. Télécharger le fichier `.spk`.

> Cas d'un paquet déjà installé depuis le Centre de paquets : inutile de désinstaller. La tâche de mise à jour (2.6), exécutée une fois, remplace la version du Centre de paquets par la version courante.

## 2.2 Installer

1. DSM > **Centre de paquets** > **Installation manuelle** > sélectionner le `.spk` > Suivant > Accepter.
2. Ouvrir Tailscale depuis le menu principal de DSM : une page de connexion s'affiche.
3. Se connecter avec le fournisseur d'identité choisi. Le tailnet est créé automatiquement au premier appareil.
4. Le NAS apparaît dans la console https://login.tailscale.com/admin/machines avec une adresse en `100.x.y.z`.

## 2.3 Renommer la machine

Console Tailscale > Machines > `…` du NAS > **Edit machine name** : par exemple `nas`. Avec MagicDNS (activé par défaut), le NAS sera joignable sous ce nom.

## 2.4 Désactiver l'expiration de clé du NAS

Par défaut, chaque appareil doit se réauthentifier périodiquement (180 jours). Pour un serveur sans écran, c'est une cause classique de perte d'accès.

Console > Machines > `…` du NAS > **Disable key expiry**.

Ne **pas** le faire pour le Mac et l'iPhone : l'expiration y est une protection utile en cas de perte ou de vol.

## 2.5 Activer le mode TUN (connexions sortantes)

Sous DSM 7, le paquet fonctionne par défaut sans interface réseau virtuelle : les applications du NAS ne peuvent pas initier de connexions vers le tailnet. Ce n'est pas bloquant pour l'accès à DSM depuis l'extérieur, mais Tailscale recommande de l'activer.

DSM > **Panneau de configuration > Planificateur de tâches > Créer > Tâche déclenchée > Script défini par l'utilisateur** :

- Tâche : `Tailscale TUN`
- Utilisateur : `root`
- Événement : **Démarrage**
- Paramètres de tâche > Script :

```sh
/var/packages/Tailscale/target/bin/tailscale configure-host; synosystemctl restart pkgctl-Tailscale.service
```

Exécuter la tâche une première fois (clic droit > Exécuter) ou redémarrer le NAS. À refaire après chaque mise à jour du paquet (la tâche de démarrage le fait au prochain redémarrage).

## 2.6 Mise à jour automatique

**Planificateur de tâches > Créer > Tâche planifiée > Script défini par l'utilisateur** :

- Tâche : `Tailscale mise à jour`
- Utilisateur : `root`
- Planification : quotidienne, par exemple 4 h 30
- Script :

```sh
tailscale update --yes; /var/packages/Tailscale/target/bin/tailscale configure-host; synosystemctl restart pkgctl-Tailscale.service
```

Activer dans **Paramètres** la notification par courriel en cas d'échec si la messagerie DSM est configurée.

## 2.7 Pare-feu DSM

Si le pare-feu DSM est activé, ajouter une règle **avant** la règle de refus :

**Panneau de configuration > Sécurité > Pare-feu > Modifier les règles > Créer** :

- Ports : les ports retenus (voir fiche 4), ou « Tout » dans un premier temps
- IP source : **Sous-réseau** `100.64.0.0`, masque `255.192.0.0`
- Action : Autoriser

## 2.8 Accès HTTPS sans avertissement de certificat

Le certificat de DSM ne couvre pas l'adresse 100.x ni le nom `nas` : le navigateur affiche un avertissement. Solution retenue : faire publier DSM par Tailscale (`tailscale serve`), avec un certificat Let's Encrypt émis et renouvelé automatiquement, joignable **uniquement depuis le tailnet**.

1. Console Tailscale > **DNS** > Certificats HTTPS > **Activer HTTPS**. MagicDNS doit être actif (il l'est par défaut).
2. DSM > Planificateur de tâches > Créer > Tâche déclenchée > Script défini par l'utilisateur :
   - Tâche : `Tailscale - publication HTTPS de DSM`
   - Utilisateur : `root` ; Événement : Démarrage
   - Script :

```sh
/var/packages/Tailscale/target/bin/tailscale serve --bg https+insecure://localhost:5001
```

3. Sélectionner la tâche > **Exécuter** (une fois ; la configuration est ensuite conservée, la tâche au démarrage n'est qu'une sécurité).
4. Ouvrir `https://nas.<nom-du-tailnet>.ts.net` depuis un appareil Tailscale. Le certificat est émis à la première ouverture (jusqu'à 30 secondes).

Points de vigilance :
- Le nom complet de la machine est inscrit dans les registres publics de transparence des certificats. Il ne révèle ni adresse ni donnée.
- Ne **jamais** utiliser `tailscale funnel`, qui publierait DSM sur Internet.
- Pour annuler : `tailscale serve reset` (tâche root exécutée une fois), puis supprimer la tâche.

## 2.9 Ce qu'il ne faut pas activer

- **Exit node** sur le NAS : inutile ici et fait transiter du trafic Internet par le domicile.
- **Subnet router** (`--advertise-routes`) : inutile tant que seul le NAS doit être joint. À n'envisager que pour atteindre d'autres équipements du réseau local (box, passerelle Ecowitt), et alors en le restreignant par ACL.
- **Funnel** / **Serve** public : exposerait un service sur Internet, à l'opposé de l'objectif.

## Limites connues (documentation Tailscale)

- Tailscale SSH n'est pas disponible sur Synology : utiliser le SSH de DSM.
- Lors d'un passage de version majeure de DSM, désinstaller puis réinstaller Tailscale, et ne pas faire la mise à niveau à distance via Tailscale.
