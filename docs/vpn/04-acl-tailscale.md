# 4. Règles d'accès (ACL) Tailscale

Par défaut, tout appareil du tailnet peut joindre tous les ports de tous les autres. L'objectif est de n'ouvrir que le strict nécessaire vers le NAS.

## 4.1 Étiqueter le NAS

Console > **Access controls** : ajouter un propriétaire d'étiquette (voir politique ci-dessous), enregistrer, puis Machines > `…` du NAS > **Edit ACL tags** > `tag:nas`.

Remarque : un appareil étiqueté n'est plus rattaché à un utilisateur ; son expiration de clé est en principe désactivée : le vérifier dans la console (colonne « Expiry »).

## 4.2 Politique proposée

Console > **Access controls** > éditeur JSON. Remplacer la politique par défaut par :

```jsonc
{
  // Qui peut poser l'étiquette tag:nas : les administrateurs du tailnet
  "tagOwners": {
    "tag:nas": ["autogroup:admin"]
  },

  "grants": [
    // Mes appareils (Mac, iPhone) vers le NAS : DSM HTTPS, SMB, SSH uniquement
    {
      "src": ["autogroup:member"],
      "dst": ["tag:nas"],
      "ip":  ["tcp:5001", "tcp:445", "tcp:22"]
    },
    // Mes appareils entre eux (facultatif ; supprimer si inutile)
    {
      "src": ["autogroup:member"],
      "dst": ["autogroup:self"],
      "ip":  ["*"]
    }
  ],

  // Tests automatiques : l'enregistrement est refusé si une règle les contredit
  "tests": [
    {
      "src":    "autogroup:member",
      "accept": ["tag:nas:5001", "tag:nas:445"],
      "deny":   ["tag:nas:5000", "tag:nas:8787"]
    }
  ]
}
```

Ajuster la liste des ports selon les usages réels :

| Usage | Port |
|---|---|
| DSM HTTPS | 5001 |
| SMB (Finder) | 445 |
| SSH | 22 (à retirer si SSH n'est pas utilisé) |
| Synology Drive | 6690 |
| Synology Photos / DS File | passent par 5001 |
| Collecteur Ecowitt (`compose.yaml`, port 8787) | **non exposé** : il ne reçoit que la passerelle météo du réseau local |
| DSM HTTP | 5000 : **non exposé**, HTTPS uniquement |

## 4.3 Renforcements facultatifs

- **Tailnet Lock** (console > Settings) : un nouvel appareil doit être signé par un appareil de confiance, ce qui protège contre une compromission du serveur de coordination. Utile mais impose de conserver les clés de déverrouillage en lieu sûr.
- **Device approval** (console > Settings > Device management) : chaque nouvel appareil doit être approuvé manuellement.
