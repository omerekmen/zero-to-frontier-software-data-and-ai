"""A key and a certificate that we sign ourselves. Chapter 4.9 explains both."""

import base64
import hashlib
import ssl
import subprocess
from pathlib import Path


def make_keys(folder: Path, *names: str) -> str:
    """Writes key.pem and certificate.pem. Returns the fingerprint of the key.

    A browser that knows this fingerprint trusts exactly this key, and no other."""
    key, certificate = folder / "key.pem", folder / "certificate.pem"
    wishes = "-x509 -newkey ec -pkeyopt ec_paramgen_curve:P-256 -nodes -days 10"
    subject = ["-subj", "/CN=Rides", "-addext"]
    subject += ["subjectAltName=" + ",".join(f"DNS:{name}" for name in names)]
    files = ["-keyout", str(key), "-out", str(certificate)]
    command = ["openssl", "req", *wishes.split(), *subject, *files]
    subprocess.run(command, check=True, capture_output=True)
    command = ["openssl", "pkey", "-in", str(key), "-pubout", "-outform", "der"]
    public = subprocess.run(command, check=True, capture_output=True).stdout
    return base64.b64encode(hashlib.sha256(public).digest()).decode()


def server_keys(folder: Path, *languages: str) -> ssl.SSLContext:
    """What a server needs for encrypted connections, and the languages it offers."""
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(folder / "certificate.pem", folder / "key.pem")
    context.set_alpn_protocols(list(languages))
    return context
