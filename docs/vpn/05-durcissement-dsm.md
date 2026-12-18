# 5. Durcissement de DSM et de la box

À réaliser après validation de l'accès Tailscale (fiche 3.3). Les intitulés de menus correspondent à DSM 7.2 et ultérieur et peuvent légèrement varier.

## 5.1 Comptes

1. **Compte `admin` par défaut désactivé** : Panneau de configuration > Utilisateur et groupe > `admin` > Modifier > Désactiver ce compte.
2. **Compte `guest` désactivé** (vérifier).
3. **Double authentification obligatoire pour les administrateurs** : Panneau de configuration > Utilisateur et groupe > Avancé > Vérification en 2 étapes > appliquer au groupe `administrators`. Utiliser une application TOTP ou Secure SignIn ; conserver les codes de secours hors du NAS.
4. **Politique de mot de passe** : même onglet Avancé > Règles de mot de passe (longueur ≥ 12, complexité).
5. Les comptes d'usage courant ne doivent pas appartenir au groupe `administrators`.

## 5.2 Protection contre les intrusions

- **Blocage automatique** : Panneau de configuration > Sécurité > Protection > Activer le blocage auto (par exemple 5 tentatives en 5 minutes, expiration du blocage : jamais ou 30 jours).
- **Protection de compte** : même écran, activer pour les clients non fiables.
- **Protection DoS** : activer si proposée pour l'interface réseau.

## 5.3 Pare-feu DSM

Panneau de configuration > Sécurité > Pare-feu > Activer, profil par défaut, règles dans cet ordre :

| # | Ports | Source | Action |
|---|---|---|---|
| 1 | Tout | Sous-réseau du réseau local (ex. `192.168.1.0/255.255.255.0`, à adapter) | Autoriser |
| 2 | Tout (ou ports de la fiche 4) | `100.64.0.0` / `255.192.0.0` (Tailscale) | Autoriser |
| 3 | Tout | Tout | **Refuser** |

Vérifier l'adresse du réseau local relevée en fiche 1.3 avant d'enregistrer, pour ne pas se couper l'accès. En cas d'erreur, l'accès console reste possible depuis le réseau local après réinitialisation mode 1 (bouton RESET 4 s), qui réinitialise notamment le pare-feu.

## 5.4 Services réseau

- **HTTPS forcé** : Panneau de configuration > Réseau > Paramètres de connectivité (ou Connexion > Paramètres HTTP) > Rediriger automatiquement HTTP vers HTTPS.
- **SSH** : Panneau de configuration > Terminal et SNMP. Désactiver si non utilisé ; sinon, conserver et le limiter par le pare-feu et les ACL.
- **Services de fichiers** : désactiver SMB1, AFP, FTP, NFS non utilisés (Panneau de configuration > Services de fichiers).

## 5.5 Fermer l'accès externe historique

Seulement une fois Tailscale validé depuis l'extérieur :

1. **QuickConnect** : Panneau de configuration > Accès externe > QuickConnect > décocher « Activer QuickConnect ».
   - Impact : les applications mobiles Synology configurées avec l'ID QuickConnect doivent être reconfigurées avec `nas` (fiche 3.2).
   - Impact : les liens de partage DSM envoyés à des tiers via QuickConnect cessent de fonctionner. Si ce besoin existe, il ne peut pas être couvert par Tailscale sans compte invité ; l'arbitrer avant de désactiver.
2. **Configuration du routeur (UPnP)** dans DSM : supprimer toute règle.
3. **DDNS** Synology : supprimer s'il n'a plus d'usage.
4. **Box** : supprimer les redirections de ports vers le NAS et **désactiver UPnP**.

## 5.6 Conseiller de sécurité

Panneau de configuration > **Conseiller de sécurité** > Analyser, avec la liste de vérification « Pour le travail » ou « Pour un usage personnel ». Planifier une analyse hebdomadaire et traiter les alertes.

## 5.7 Mises à jour

Panneau de configuration > Mise à jour et restauration > Paramètres de mise à jour : installer automatiquement les **mises à jour importantes** (correctifs de sécurité), notification pour les autres.
