# 1. Préparation

## 1.1 Pré-requis

- DSM 7.2 et ultérieur à jour : **Panneau de configuration > Mise à jour et restauration**.
- Un compte administrateur DSM **nominatif** (pas le compte `admin` par défaut) avec double authentification active (voir fiche 5 si ce n'est pas le cas).
- Un compte du fournisseur d'identité choisi pour Tailscale (Apple, Google, Microsoft ou GitHub), **lui-même protégé par une double authentification**.

## 1.2 Sauvegarder la configuration DSM

**Panneau de configuration > Mise à jour et restauration > Sauvegarde de configuration > Sauvegarder la configuration**.

Ranger le fichier `.dss` obtenu hors du NAS, dans un emplacement chiffré. Ce fichier contient la configuration des comptes : le traiter comme confidentiel.

## 1.3 État des lieux de l'exposition actuelle

Noter, avant toute modification :

| Point de contrôle | Où | Valeur constatée |
|---|---|---|
| QuickConnect activé ? ID QuickConnect ? | Panneau de configuration > Accès externe > QuickConnect | |
| DDNS configuré ? | Panneau de configuration > Accès externe > DDNS | |
| Configuration routeur (UPnP) par DSM ? | Panneau de configuration > Accès externe > Configuration du routeur | |
| Redirections de ports sur la box | Interface d'administration de la box > NAT / redirection de ports | |
| UPnP activé sur la box ? | Interface de la box | |
| Pare-feu DSM activé ? | Panneau de configuration > Sécurité > Pare-feu | |
| Adresse IP locale du NAS | Panneau de configuration > Réseau > Interface réseau | |

Si des redirections de ports existent déjà vers le NAS (5000, 5001, 443, 80…), les noter : elles seront supprimées en fiche 5.

## 1.4 Retour arrière

Tant que la fiche 6 n'est pas validée, **QuickConnect reste actif** : il constitue l'accès de secours. Il sera désactivé seulement à la fin.
