"""Loopback-only NextSupport acceptance fixture. No provider or institution data."""
import base64
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import subprocess
import sys
import time
from urllib.error import HTTPError
from urllib.request import ProxyHandler, Request, build_opener

ISSUER = "http://127.0.0.1:18199/realms/synthetic"
SYSTEM = "11111111-1111-4111-8111-111111111111"
OTHER = "22222222-2222-4222-8222-222222222222"
BASE = "http://127.0.0.1:18197/api/nextsupport"
CLIENT = build_opener(ProxyHandler({}))


def b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def rs256(key, institution=SYSTEM, audience="nextsupport-api", roles=("nextsupport.view",)):
    header = b64(json.dumps({"alg": "RS256", "typ": "JWT", "kid": "fixture"}).encode())
    now = int(time.time())
    claims = b64(json.dumps({"sub": "synthetic-viewer", "iss": ISSUER,
                            "institution_id": institution, "aud": [audience],
                            "iat": now, "exp": now + 120,
                            "realm_access": {"roles": list(roles)}}).encode())
    data = f"{header}.{claims}".encode()
    signature = subprocess.run(["openssl", "dgst", "-sha256", "-sign", key],
                               input=data, capture_output=True, check=True).stdout
    return data.decode() + "." + b64(signature)


def jwks(key):
    modulus = subprocess.run(["openssl", "rsa", "-in", key, "-noout", "-modulus"],
                             capture_output=True, check=True, text=True).stdout.strip().split("=", 1)[1]
    material = {"keys": [{"kty": "RSA", "alg": "RS256", "use": "sig", "kid": "fixture",
                          "n": b64(bytes.fromhex(modulus)), "e": "AQAB"}]}

    class Server(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.path != "/jwks":
                self.send_error(404)
                return
            payload = json.dumps(material).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, *_):
            pass

    ThreadingHTTPServer(("127.0.0.1", 18199), Server).serve_forever()


def request(path, expect, token=None, data=None):
    headers = {"Content-Type": "application/json"} if data is not None else {}
    if token:
        headers["Authorization"] = "Bearer " + token
    try:
        r = CLIENT.open(Request(BASE + path, headers=headers, data=data), timeout=6)
    except HTTPError as e:
        r = e
    with r:
        if r.status != expect:
            raise AssertionError(f"Unexpected status for {path}: {r.status} != {expect}")
        if expect == 200:
            return json.load(r)


def test(key):
    for _ in range(40):
        try:
            info = request("/health", 200)
            if info.get("status") != "ok" or info.get("service") != "nextsupport":
                raise AssertionError("Wrong module returned health")
            break
        except OSError:
            time.sleep(2)
    else:
        raise AssertionError("NextSupport never reached healthy runtime")
    request("/online/modules", 401)
    request("/online/modules", 401, rs256(key, audience="different-api"))
    request("/online/modules", 403, rs256(key, institution=OTHER))
    request("/online/modules", 403, rs256(key, roles=()))
    valid = rs256(key)
    modules = request("/online/modules", 200, valid)
    if {row["id"] for row in modules} != {"nextsupport"}:
        raise AssertionError("Unexpected module visibility")
    if not request("/online/nextsupport/guides", 200, valid):
        raise AssertionError("Pinned guide unavailable without NextAI")
    dashboard = request("/dashboard", 200, valid)
    if dashboard.get("moduleCount") != 1:
        raise AssertionError("Unexpected authorized module count")
    request("/tickets", 410, valid)
    request("/online/nextsupport/answer", 503, valid, b'{"question":"How does online support work?"}')
    print("PASS: loopback health; anonymous and wrong audience denied; wrong institution and scope denied; filtered module, guide, dashboard; retired tickets 410; absent model 503")


if __name__ == "__main__":
    {"serve": jwks, "test": test}[sys.argv[1]](sys.argv[2])
