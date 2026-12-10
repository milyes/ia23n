# IA23N - Rapports JSON signés et vérifiables

Prototype Python (stdlib uniquement) pour signer et vérifier des rapports
JSON en local. Testé sur Android/Termux.

## Usage
    python ia_report.py all "UN DANS L"   # signe un rapport + génère dashboard.html
    python ia_report.py verify            # vérifie tout (code retour 1 si échec)
    python ia_report.py dashboard         # régénère dashboard.html

## Fonctionnement
- Clé HMAC : variable IA_HMAC_KEY ou fichier .ia_key (créé au premier lancement). Ne la publiez jamais.
- Lexique : copiez lexique.example.json en lexique.json et complétez-le.
  Format : {"MOT": ["ACTION", "description"]}. Les mots absents sont marqués INCONNU.
- Drift : même entrée, encodage différent du rapport précédent.

## Limites
- Lexique manuel et petit
- Pas de connecteur Snowflake
- Le HMAC prouve la non-modification, pas l'exactitude du contenu
- Clé locale : qui la possède peut re-signer un fichier modifié
- Supprimer un rapport n'est pas détecté
- Un rapport signé sur un appareil ne se vérifie pas sur un autre (clé différente, donc FAIL)

## BETA
Je cherche 3 testeurs data/ML. Retours bienvenus via issues ou message.
# ia23n-beta
