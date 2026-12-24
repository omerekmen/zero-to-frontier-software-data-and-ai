"""Do the two files in settings/ keep their promises? Asks a real nginx and a real Caddy.

Usage, as administrator: python servers.py NGINX CADDY, two folders with the unpacked images.
Only the ports are others here, and nginx gets passports that we have made by hand."""

import http.client
import shutil
import socket
import ssl
import subprocess
import sys
import tempfile
import threading
import time
import warnings
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

from offices import Papers

PLAIN, SECURE, SETTINGS = 8080, 8443, Path(__file__).parent / "settings"
# In the open internet, Caddy asks a real office. Here it has to be its own one.
FOR_CADDY = f"""{{
    http_port {PLAIN}
    https_port {SECURE}
    local_certs
    skip_install_trust
    admin off
}}
"""


class App(BaseHTTPRequestHandler):
    """The app of Rides. It knows nothing about locks."""

    def do_GET(self) -> None:
        self.send_response(200)
        self.end_headers()
        self.wfile.write(f"7.05 (you came with {self.scheme})".encode())

    @property
    def scheme(self) -> str:
        return self.headers["X-Forwarded-Proto"]

    def log_message(self, *_: object) -> None:
        pass


def prepare_nginx(root: Path) -> list[str]:
    settings = (SETTINGS / "rides.conf").read_text()
    settings = settings.replace("listen 80;", f"listen {PLAIN};")
    settings = settings.replace("listen 443 ssl;", f"listen {SECURE} ssl;")
    (root / "etc/nginx/conf.d/default.conf").write_text(settings)
    place = root / "etc/letsencrypt/live/rides.example"
    place.mkdir(parents=True, exist_ok=True)
    papers = Papers.new("rides.example")
    papers.save(place)
    (place / "chain.pem").rename(place / "fullchain.pem")
    (place / "key.pem").rename(place / "privkey.pem")
    shutil.copy(place / "root.pem", root / "tmp/root.pem")
    return ["nginx", "-g", "daemon off;"]


def prepare_caddy(root: Path) -> list[str]:
    settings = (SETTINGS / "Caddyfile").read_text()
    (root / "etc/caddy/Caddyfile").write_text(FOR_CADDY + settings)
    return [
        "env",
        "XDG_DATA_HOME=/tmp",
        "caddy",
        "run",
        "--config",
        "/etc/caddy/Caddyfile",
    ]


def visit(trust: ssl.SSLContext) -> ssl.SSLSocket:
    wire = socket.create_connection(("127.0.0.1", SECURE), timeout=5)
    return trust.wrap_socket(wire, server_hostname="rides.example")


def look(root: Path) -> None:
    plain = http.client.HTTPConnection("127.0.0.1", PLAIN)
    plain.request("GET", "/price?from=Airport", headers={"Host": "rides.example"})
    answer = plain.getresponse()
    print(f"    http:          {answer.status} to {answer.headers['Location']}")
    for name in ("tmp/root.pem", "tmp/caddy/pki/authorities/local/root.crt"):
        if (root / name).exists():
            trust = ssl.create_default_context(cafile=root / name)
    with visit(trust) as talk:
        talk.sendall(b"GET /price HTTP/1.1\r\nHost: rides.example\r\n\r\n")
        secure = http.client.HTTPResponse(talk)
        secure.begin()
        print(f"    https:         {secure.status}, {secure.read().decode()}")
        print("    for next time:", secure.headers["Strict-Transport-Security"])
        print(
            "    the lock:     ",
            talk.version(),
            talk.group(),
            (talk.cipher() or "?")[0],
        )
    trust.set_alpn_protocols(["h2", "http/1.1"])
    with visit(trust) as talk:
        print("    language:     ", talk.selected_alpn_protocol())
    trust.set_ciphers(
        "DEFAULT@SECLEVEL=0"
    )  # otherwise our own side refuses the old ones
    trust.minimum_version = ssl.TLSVersion.TLSv1
    for version in (ssl.TLSVersion.TLSv1_2, ssl.TLSVersion.TLSv1_1):
        trust.maximum_version = version
        try:
            with visit(trust) as talk:
                print("    older visitor:", talk.version())
        except ssl.SSLError as error:
            print("    even older:   ", error.reason)


def main(nginx: Path, caddy: Path) -> None:
    app = HTTPServer(("127.0.0.1", 8000), App)
    threading.Thread(target=app.serve_forever, daemon=True).start()
    for name, root, prepare in (
        ("nginx", nginx, prepare_nginx),
        ("Caddy", caddy, prepare_caddy),
    ):
        with tempfile.TemporaryFile() as log:
            command = ["chroot", str(root), *prepare(root)]
            server = subprocess.Popen(command, stdout=log, stderr=log)
            time.sleep(3)
            print(name)
            try:
                look(root)
            finally:
                server.terminate()
                server.wait()


if __name__ == "__main__":
    warnings.simplefilter("ignore", DeprecationWarning)  # we know that TLS 1.1 is old
    main(Path(sys.argv[1]), Path(sys.argv[2]))
