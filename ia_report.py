#!/usr/bin/env python3
"""
ia_report.py - encode un texte, signe le rapport (HMAC-SHA256),
vérifie les signatures et génère un dashboard HTML.
Stdlib uniquement : fonctionne tel quel dans Termux.

Usage :
  python ia_report.py sign "UN DANS L"   # crée un rapport signé
  python ia_report.py verify             # vérifie tous les rapports (code retour 1 si échec)
  python ia_report.py dashboard          # génère dashboard.html (vérification incluse)
  python ia_report.py all "UN DANS L"    # sign + dashboard

Clé : variable d'environnement IA_HMAC_KEY, sinon fichier .ia_key
(créé automatiquement, droits 600). Ne la publiez jamais.
Lexique : lexique.json optionnel {"MOT": ["ACTION", "description"]}
"""
import hashlib
import hmac
import html
import json
import os
import secrets
import sys
from datetime import datetime, timezone
from pathlib import Path

BASE = Path(__file__).resolve().parent
REPORTS = BASE / "rapports"
KEY_FILE = BASE / ".ia_key"
LEXICON_FILE = BASE / "lexique.json"
PIPELINE = "IA_PIPELINE_V1"

LEXICON = {
    "UN": ("INITIER", "Demarrer un nouveau concept ou processus"),
    "DANS": ("INCLUSION", "Definir un espace ou un contexte d'operation"),
    "ML": ("CONTEXTE_ML", "Domaine apprentissage automatique"),
    "OBSERVABILITY": ("OBSERVER", "Surveiller l'etat d'un systeme"),
    "ACTIVE": ("ACTIVER", "Passer un etat a actif"),
}


def load_lexicon():
    lex = dict(LEXICON)
    if LEXICON_FILE.exists():
        extra = json.loads(LEXICON_FILE.read_text(encoding="utf-8"))
        lex.update({k.upper(): tuple(v) for k, v in extra.items()})
    return lex


def get_key() -> bytes:
    env = os.environ.get("IA_HMAC_KEY")
    if env:
        return env.encode()
    if not KEY_FILE.exists():
        KEY_FILE.write_text(secrets.token_hex(32))
        os.chmod(KEY_FILE, 0o600)
        print(f"[info] Nouvelle clé générée : {KEY_FILE.name}")
    return KEY_FILE.read_text().strip().encode()


def canonical(payload: dict) -> bytes:
    """Sérialisation déterministe : ce qui est signé."""
    return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False).encode("utf-8")


def sign(payload: dict) -> str:
    return hmac.new(get_key(), canonical(payload), hashlib.sha256).hexdigest()


def encode(text: str):
    """Encodage par mot. Les mots absents du lexique sont marqués INCONNU."""
    lex = load_lexicon()
    seq = []
    for word in text.upper().split():
        if word in lex:
            action, desc = lex[word]
            seq.append({"token": word, "action": action, "desc": desc, "known": True})
        else:
            seq.append({"token": word, "action": "INCONNU",
                        "desc": "Absent du lexique", "known": False})
    return seq


def seq_hash(seq) -> str:
    return hashlib.sha256(canonical({"s": seq})).hexdigest()


def load_reports():
    REPORTS.mkdir(exist_ok=True)
    out = []
    for f in sorted(REPORTS.glob("rapport_*.json")):
        try:
            out.append((f, json.loads(f.read_text(encoding="utf-8"))))
        except json.JSONDecodeError:
            out.append((f, None))
    return out


def verify_report(data) -> bool:
    if not data or "hmac" not in data:
        return False
    payload = {k: v for k, v in data.items() if k != "hmac"}
    return hmac.compare_digest(sign(payload), data["hmac"])


def create_report(text: str) -> Path:
    seq = encode(text)
    h = seq_hash(seq)

    # Drift = même entrée, encodage différent du dernier rapport. None si 1er rapport.
    drift = None
    for _, d in reversed(load_reports()):
        if d and d.get("original") == text.upper():
            drift = d.get("seq_hash") != h
            break

    now = datetime.now(timezone.utc)
    payload = {
        "timestamp": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "original": text.upper(),
        "pipeline": PIPELINE,
        "sequence": seq,
        "seq_hash": h,
        "drift": drift,
        "unknown_tokens": sum(1 for s in seq if not s["known"]),
    }
    report = dict(payload, hmac=sign(payload))
    REPORTS.mkdir(exist_ok=True)
    path = REPORTS / f"rapport_{now.strftime('%Y%m%dT%H%M%SZ')}.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"[ok] {path.name} (inconnus : {payload['unknown_tokens']})")
    return path


def cmd_verify() -> bool:
    all_ok = True
    for f, d in load_reports():
        ok = verify_report(d)
        all_ok &= ok
        print(f"[{'OK' if ok else 'FAIL'}] {f.name}")
    return all_ok


CSS = """body{background:#080b0a;color:#33ff99;font-family:monospace;padding:12px}
h1{font-size:1.1em}.card{border:1px solid #1b7a4d;border-radius:6px;padding:10px;margin:10px 0}
.ok{color:#33ff99}.fail{color:#ff4d4d;font-weight:bold}.warn{color:#ffcc33}
.dim{color:#7fbf9f}.seq div{margin-left:12px}"""


def render_card(f, d) -> str:
    e = html.escape
    ok = verify_report(d)
    if d is None:
        return f'<div class="card"><b>{e(f.name)}</b><br><span class="fail">JSON illisible</span></div>'
    integ = '<span class="ok">OK</span>' if ok else '<span class="fail">FAIL (modifié ou clé différente)</span>'
    drift = d.get("drift")
    drift_txt = ('<span class="dim">N/A (1er rapport)</span>' if drift is None else
                 '<span class="warn">True</span>' if drift else '<span class="ok">False</span>')
    rows = "".join(
        f'<div class="{"" if s["known"] else "warn"}">[{e(s["token"])}] -&gt; '
        f'{e(s["action"])} <span class="dim">- {e(s["desc"])}</span></div>'
        for s in d.get("sequence", []))
    return (f'<div class="card"><b>{e(f.name)}</b><br>'
            f'Timestamp: {e(str(d.get("timestamp")))}<br>Original: {e(str(d.get("original")))}<br>'
            f'Integrity (HMAC recalculé): {integ}<br>Drift: {drift_txt}<br>'
            f'Tokens inconnus: {e(str(d.get("unknown_tokens")))}<br>'
            f'HMAC: {e(str(d.get("hmac", ""))[:16])}...<div class="seq">{rows}</div></div>')


def cmd_dashboard() -> Path:
    reports = load_reports()
    cards = "".join(render_card(f, d) for f, d in reversed(reports))
    bad = sum(1 for _, d in reports if not verify_report(d))
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    page = (f'<!doctype html><html lang="fr"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width,initial-scale=1">'
            f'<title>Dashboard</title><style>{CSS}</style></head><body>'
            f'<h1>{PIPELINE} - DASHBOARD</h1>'
            f'<div class="dim">Généré le {now} | Rapports: {len(reports)} | Échecs: {bad}</div>'
            f'{cards}</body></html>')
    out = BASE / "dashboard.html"
    out.write_text(page, encoding="utf-8")
    print(f"[ok] {out.name} ({len(reports)} rapports, {bad} échec(s))")
    return out


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 0
    cmd = args[0]
    text = " ".join(args[1:]).strip()
    if cmd in ("sign", "all"):
        if not text:
            print("Texte manquant.")
            return 2
        create_report(text)
    if cmd in ("dashboard", "all"):
        cmd_dashboard()
    if cmd == "verify":
        return 0 if cmd_verify() else 1
    if cmd not in ("sign", "all", "dashboard", "verify"):
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
