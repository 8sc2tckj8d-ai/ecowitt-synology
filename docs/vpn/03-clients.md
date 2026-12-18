# 3. Clients Mac et iPhone

## 3.1 Installation

- **Mac** : Tailscale depuis le Mac App Store (ou https://tailscale.com/download).
- **iPhone** : Tailscale depuis l'App Store.
- **Windows, Android, Linux** : https://tailscale.com/download.

Se connecter avec **le même compte** que pour le NAS. Chaque appareil apparaît dans la console.

## 3.2 Accès aux services du NAS

Tailscale actif sur le client, le NAS est joignable par son nom MagicDNS (`nas`) ou son adresse `100.x.y.z` :

| Service | Adresse |
|---|---|
| DSM (web), recommandé | `https://nas.<nom-du-tailnet>.ts.net` (certificat valide, voir fiche 2.8) |
| DSM (web), secours | `https://<nom-machine>:5001` ou `https://100.x.y.z:5001` (avertissement de certificat) |
| Fichiers (SMB) sur Mac | Finder > Aller > Se connecter au serveur > `smb://nas` |
| DS File / Synology Photos / Drive (iPhone) | Adresse du serveur : `nas` ou `100.x.y.z`, avec HTTPS |
| SSH | `ssh utilisateur@nas` |

Par l'adresse 100.x ou le nom court, le navigateur signale un certificat non conforme : c'est attendu, le tunnel est déjà chiffré par WireGuard. L'adresse `ts.net` de la fiche 2.8 supprime cet avertissement.

**iPhone et VPN professionnel** : iOS n'active qu'un VPN à la fois. Lorsqu'un VPN professionnel (AnyConnect, etc.) est actif, Tailscale est coupé et le NAS n'est plus joignable par ce moyen.

## 3.3 Test hors domicile

Désactiver le Wi-Fi de l'iPhone (4G/5G), activer Tailscale, ouvrir DSM : la connexion doit aboutir. Dans la console, la colonne de connexion indique « direct » ou « relay » (DERP) : les deux sont chiffrés de bout en bout ; « relay » est simplement plus lent.

## 3.4 Perte ou vol d'un appareil

Console > Machines > appareil > **Remove**. L'accès est révoqué immédiatement, indépendamment du mot de passe DSM.
