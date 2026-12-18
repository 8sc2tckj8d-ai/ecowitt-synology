# 0. Choix de la solution

## Options comparées

| Critère | **Tailscale** (retenu) | VPN Server Synology (OpenVPN) | WireGuard « nu » (conteneur) |
|---|---|---|---|
| Port à ouvrir sur la box | **Aucun** | Oui (UDP 1194) | Oui (UDP 51820) |
| Exposition du NAS sur Internet | Nulle | Port VPN visible et attaquable | Port visible mais silencieux (WireGuard ne répond pas aux paquets non authentifiés) |
| Fonctionne derrière CGNAT / 4G / réseau d'entreprise | Oui (relais DERP en secours) | Non si CGNAT | Non si CGNAT |
| Authentification | Fournisseur d'identité (Apple, Google, Microsoft, GitHub…) + 2FA de ce fournisseur | Comptes DSM + certificat | Clés uniquement |
| Contrôle d'accès fin | ACL centralisées | Limité | À construire (pare-feu) |
| Maintenance | Faible (mise à jour planifiée) | Faible | Élevée (conteneur, clés, DNS dynamique) |
| Dépendance à un tiers | **Oui** (serveur de coordination Tailscale, société américaine) | Non | Non |
| Coût | Gratuit en usage personnel | Gratuit | Gratuit |

WireGuard n'est pas proposé nativement par DSM 7.2 (spécification vérifiée ; à reconfirmer pour 7.4) : VPN Server ne gère qu'OpenVPN, L2TP/IPSec et PPTP (PPTP est obsolète et à proscrire).

## Pourquoi Tailscale

1. C'est la seule option qui ne **requiert aucune ouverture de port** : le NAS établit lui-même une connexion sortante.
2. Le trafic est **chiffré de bout en bout** (WireGuard) ; le serveur de coordination ne voit pas le contenu des échanges.
3. Les ACL permettent de n'exposer que DSM, SMB et SSH.

## Point de vigilance (à arbitrer)

Tailscale Inc. héberge le serveur de coordination aux États-Unis. Il connaît des **métadonnées** : liste des appareils, adresses IP publiques, identité du compte, horodatages de connexion. Il ne voit pas les fichiers échangés.

- Pour un usage personnel, ce risque est généralement jugé acceptable.
- Si l'on souhaite l'éviter : **Headscale** (serveur de coordination auto-hébergé, compatible avec les clients Tailscale) ou **OpenVPN via VPN Server** avec un port ouvert, au prix d'une exposition et d'une maintenance supérieures.
- Pour des données professionnelles, la politique de sécurité de l'organisation concernée prévaut.
