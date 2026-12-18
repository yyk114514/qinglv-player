#!/usr/bin/env python3
import os, sys, json, base64, hashlib
TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS); sys.path.insert(0, os.path.join(TOOLS, "vendor"))
from pureapk import signature as sig
ROOT = os.path.dirname(TOOLS)
out = os.path.join(ROOT, "build", "qinglv-release-key.json")
os.makedirs(os.path.dirname(out), exist_ok=True)
if os.path.exists(out):
    print("key exists:", out); sys.exit(0)
print("generating RSA-2048 key (pure Python, may take a moment)...", flush=True)
n, e, d = sig.generate_rsa_keypair(2048)
cert, pub = sig.build_self_signed_cert_der(n, d, e, common_name="QingLv Player", organization="QingLv", country="CN", validity_days=10950)
prof = {"n_hex": format(n, "x"), "e": e, "d_hex": format(d, "x"),
        "cert_der_b64": base64.b64encode(cert).decode(), "pubkey_der_b64": base64.b64encode(pub).decode()}
open(out, "w").write(json.dumps(prof))
print("wrote", out, "cert sha256", hashlib.sha256(cert).hexdigest())
