# Accès distant sécurisé au NAS (VPN)

Objectif : accéder à un NAS Synology depuis l'extérieur (ordinateur, téléphone) **sans ouvrir aucun port sur la box** et en réduisant la surface d'attaque du NAS.

> Guide facultatif, indépendant de la station météo. Fourni tel quel, sans support. Les noms, adresses et ports cités sont des exemples.

Solution retenue : **Tailscale** (réseau privé maillé fondé sur WireGuard), installé comme paquet DSM.

> Ces fiches sont un mode opératoire. Rien n'est configuré automatiquement : chaque étape est exécutée manuellement par l'administrateur du NAS, dans l'ordre.

## Parcours

| Étape | Fiche | Durée indicative |
|---|---|---|
| 0 | [Choix de la solution](00-choix-de-la-solution.md) | lecture |
| 1 | [Préparation (sauvegarde, état des lieux)](01-preparation.md) | 15 min |
| 2 | [Installation de Tailscale sur le NAS](02-installation-tailscale.md) | 20 min |
| 3 | [Clients Mac et iPhone](03-clients.md) | 10 min |
| 4 | [Règles d'accès (ACL) Tailscale](04-acl-tailscale.md) | 15 min |
| 5 | [Durcissement de DSM et de la box](05-durcissement-dsm.md) | 30 min |
| 6 | [Vérifications et exploitation courante](06-verification-exploitation.md) | 15 min + suivi |

## Principes

- **Aucune redirection de port** sur la box ; UPnP désactivé.
- **QuickConnect désactivé** une fois Tailscale validé (il exposait DSM via les relais Synology).
- **Double authentification** partout : compte Tailscale (via le fournisseur d'identité) et comptes DSM.
- **Moindre privilège** : seuls les ports utiles du NAS sont joignables depuis le tailnet.
- **Retour arrière** possible à chaque étape (QuickConnect reste actif tant que Tailscale n'est pas validé).

## Sources de référence

- Tailscale, *Access Synology NAS from anywhere* : https://tailscale.com/kb/1131/synology
- Tailscale, *Tailscale policy syntax / grants* : https://tailscale.com/kb/1337/policy-syntax
- Synology, spécifications VPN Server DSM 7.2 : https://www.synology.com/fr-fr/dsm/7.2/software_spec/vpn_server

Dernière vérification des sources : décembre 2026. Les menus DSM et la console Tailscale évoluent : en cas d'écart, la documentation de l'éditeur fait foi.
