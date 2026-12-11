# IA23N v1.1 - Audit Local-First, Zero-Trust

100% local. 0 cloud. 0 serveur. Termux / Android.

Ce que ca fait :
- Encode un texte avec un lexique semantique
- Signe chaque rapport avec HMAC-SHA256
- Detecte la derive / tamper
- Journal append-only chaine audit_chain.jsonl
- Dashboard HTML local

Preuve v1.1b :
(True, 'OK - 17 evenements verifies')
(False, 'ligne 1 : hash ne matche pas - payload modifie')
17 rapports verifies, tamper detecte ligne 1.

Fichiers :
- ia_report.py - encode + HMAC + verify + drift + dashboard + chain
- audit_chain.jsonl - journal chaine append-only
- lexique.example.json - exemple de lexique
- .gitignore - ne pousse jamais .ia_key, .env, .key, .pem

Schema chain v1.1b :
Chaque ligne de audit_chain.jsonl est un JSON avec :
event, ts, file, file_sha256, size_bytes, prev_hash, hash
- prev_hash : hash de la ligne precedente, GENESIS pour la premiere
- file_sha256 : SHA-256 du fichier rapport brut
- hash : SHA-256 du JSON canonique sort_keys sans le champ hash

Usage :
python3 ia_report.py "UN DANS L"
python3 -c "import ia_report; print(ia_report.verify_chain())"

Securite :
- Cle HMAC via IA_HMAC_KEY ou fichier .ia_key mode 600
- Ne jamais copier .ia_key dans le repo
- Ne jamais pousser depuis ~ - home = repo dangereux
- Pousser uniquement depuis un dossier propre comme ~/ia23n-propre

Beta :
3 beta testeurs entreprise - commentez AUDIT.
