
# --- IA23N v1.1 : JOURNAL APPEND-ONLY CHAINE - OPTIONNEL, NE CASSE PAS V1.0 ---
import hashlib as _hashlib_chain
import hmac as _hmac_chain
import json as _json_chain
import os as _os_chain
import time as _time_chain

CHAIN_FILE = "audit_chain.jsonl"

def _chain_key(key=None):
    if key:
        return key.encode() if isinstance(key, str) else key
    # reutilise ta cle existante si get_key() existe deja dans ia_report.py
    try:
        k = get_key()
        return k.encode() if isinstance(k, str) else k
    except Exception:
        pass
    k = _os_chain.environ.get("IA_HMAC_KEY", "")
    if not k and _os_chain.path.exists(".ia_key"):
        with open(".ia_key", "r", encoding="utf-8") as f:
            k = f.read().strip()
    return k.encode()

def chain_event(prev_hash, payload, key=None):
    k = _chain_key(key)
    data = _json_chain.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    h = _hashlib_chain.sha256((prev_hash + data.decode()).encode()).hexdigest()
    sig = _hmac_chain.new(k, h.encode(), _hashlib_chain.sha256).hexdigest()
    return {
        "ts": _time_chain.strftime("%Y-%m-%dT%H:%M:%SZ", _time_chain.gmtime()),
        "prev_hash": prev_hash,
        "payload": payload,
        "hash": h,
        "hmac": sig
    }

def _chain_last_hash(chain_file=CHAIN_FILE):
    if not _os_chain.path.exists(chain_file):
        return "GENESIS"
    last = "GENESIS"
    with open(chain_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    last = _json_chain.loads(line).get("hash", last)
                except Exception:
                    pass
    return last

def append_chain_event(payload, chain_file=CHAIN_FILE, key=None):
    prev = _chain_last_hash(chain_file)
    ev = chain_event(prev, payload, key=key)
    with open(chain_file, "a", encoding="utf-8") as f:
        f.write(_json_chain.dumps(ev, ensure_ascii=False) + "\n")
    return ev

def verify_chain(chain_file=CHAIN_FILE, key=None):
    if not _os_chain.path.exists(chain_file):
        return True, "chaine vide / pas de fichier"
    k = _chain_key(key)
    prev = "GENESIS"
    n = 0
    with open(chain_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            n += 1
            try:
                e = _json_chain.loads(line)
            except Exception:
                return False, f"ligne {n} : JSON invalide"
            if e.get("prev_hash") != prev:
                return False, f"ligne {n} : prev_hash casse - chaine modifiee"
            data = _json_chain.dumps(e.get("payload"), sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
            h = _hashlib_chain.sha256((prev + data.decode()).encode()).hexdigest()
            if h != e.get("hash"):
                return False, f"ligne {n} : hash ne matche pas - payload modifie"
            sig = _hmac_chain.new(k, h.encode(), _hashlib_chain.sha256).hexdigest()
            if not _hmac_chain.compare_digest(sig, e.get("hmac", "")):
                return False, f"ligne {n} : hmac ne matche pas - cle differente ou faux rapport"
            prev = e.get("hash")
    return True, f"OK - {n} evenements verifies"

def chain_report_file(report_path, chain_file=CHAIN_FILE, key=None):
    with open(report_path, "r", encoding="utf-8") as f:
        report = _json_chain.load(f)
    payload = {"file": _os_chain.path.basename(report_path), "original": report.get("original"), "seq_hash": report.get("seq_hash"), "hmac_report": report.get("hmac")}
    return append_chain_event(payload, chain_file=chain_file, key=key)
# --- FIN CHAINE V1.1 ---

# --- FIX V1.1b : chain_report_file V2 - hash du fichier brut, marche pour tous les schemas ---
import hashlib as _hashlib_fix
import os as _os_fix
import json as _json_fix

def chain_report_file(report_path, chain_file=CHAIN_FILE, key=None):
    with open(report_path, "rb") as f:
        raw = f.read()
    file_hash = _hashlib_fix.sha256(raw).hexdigest()
    payload = {
        "file": _os_fix.path.basename(report_path),
        "path": report_path,
        "size_bytes": len(raw),
        "file_sha256": file_hash,
    }
    # on essaie d'extraire un identifiant si present, sans planter si absent
    try:
        r = _json_fix.loads(raw.decode("utf-8"))
        if isinstance(r, dict):
            for k in ("original", "timestamp", "pipeline_id", "schema_version", "lab"):
                if k in r:
                    payload[k] = str(r[k])[:80]
    except Exception:
        pass
    return append_chain_event(payload, chain_file=chain_file, key=key)
# --- FIN FIX V1.1b ---
