#!/usr/bin/env python3
"""IPA Installer helper: talks to the App Store Connect API with an API key.

Secrets are read from environment variables only:
  ASC_KEY_P8       contents of the .p8 key (or ASC_KEY_P8_PATH: path to it)
  ASC_KEY_ID       key id
  ASC_ISSUER_ID    issuer id
Never prints secret material.
"""
import base64, json, os, plistlib, subprocess, sys, time, urllib.request, urllib.error, datetime

API = "https://api.appstoreconnect.apple.com"
CERT_ID = os.environ.get("DIST_CERT_ID", "75FH9Y32W7")
WILDCARD_BUNDLE_RESOURCE = os.environ.get("WILDCARD_BUNDLE_ID", "5VRQ5RA67N")
PROFILE_PREFIX = "IPA Installer Ad Hoc Wildcard"


def b64url(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=")


def der_to_raw(der):
    i = 2
    if der[1] & 0x80:
        i += der[1] & 0x7F
    assert der[i] == 2
    l = der[i + 1]; r = der[i + 2:i + 2 + l]; i = i + 2 + l
    assert der[i] == 2
    l = der[i + 1]; s = der[i + 2:i + 2 + l]
    return r.lstrip(b"\0").rjust(32, b"\0") + s.lstrip(b"\0").rjust(32, b"\0")


def _sign(key_pem, msg):
    fd = os.memfd_create("k", 0)
    os.write(fd, key_pem)
    try:
        r = subprocess.run(["openssl", "dgst", "-sha256", "-sign", f"/dev/fd/{fd}"], input=msg, capture_output=True, pass_fds=(fd,))
    finally:
        os.close(fd)
    if r.returncode != 0:
        sys.exit("Could not sign with the API key (is the ASC_KEY_P8 secret the full .p8 file content?).")
    return r.stdout


_TOKEN = None


def jwt():
    global _TOKEN
    if _TOKEN:
        return _TOKEN
    key = os.environ.get("ASC_KEY_P8", "")
    if not key and os.environ.get("ASC_KEY_P8_PATH"):
        key = open(os.environ["ASC_KEY_P8_PATH"]).read()
    kid = os.environ.get("ASC_KEY_ID", "").strip()
    iss = os.environ.get("ASC_ISSUER_ID", "").strip()
    if not (key.strip() and kid and iss):
        sys.exit("Missing App Store Connect API credentials (ASC_KEY_P8 / ASC_KEY_ID / ASC_ISSUER_ID secret).")
    key = (key.replace("\\n", "\n").strip() + "\n").encode()
    now = int(time.time())
    h = b64url(json.dumps({"alg": "ES256", "kid": kid, "typ": "JWT"}, separators=(",", ":")).encode())
    p = b64url(json.dumps({"iss": iss, "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"}, separators=(",", ":")).encode())
    msg = h + b"." + p
    _TOKEN = (msg + b"." + b64url(der_to_raw(_sign(key, msg)))).decode()
    return _TOKEN


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(API + path, data=data, method=method)
    req.add_header("Authorization", "Bearer " + jwt())
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            txt = r.read().decode()
            return r.status, (json.loads(txt) if txt else {})
    except urllib.error.HTTPError as e:
        txt = e.read().decode()
        try:
            return e.code, json.loads(txt)
        except Exception:
            return e.code, {"raw": txt[:500]}


def get_all(path):
    out = []
    url = path
    while url:
        st, d = call("GET", url)
        if st != 200:
            sys.exit(f"GET {path} failed: HTTP {st} {json.dumps(d.get('errors', d))[:600]}")
        out += d.get("data", [])
        nxt = d.get("links", {}).get("next")
        url = nxt.replace(API, "") if nxt else None
    return out


def eligible_devices():
    devs = get_all("/v1/devices?limit=200")
    ok = [d for d in devs if d["attributes"].get("status") == "ENABLED" and d["attributes"].get("deviceClass") in ("IPHONE", "IPAD")]
    return ok


def parse_profile(content):
    i = content.index(b"<?xml")
    j = content.index(b"</plist>") + 8
    return plistlib.loads(content[i:j])


def profile_devices(profile_id):
    return {d["id"] for d in get_all(f"/v1/profiles/{profile_id}/devices?limit=200")}


def profile_certs(profile_id):
    return {c["id"] for c in get_all(f"/v1/profiles/{profile_id}/certificates?limit=200")}


def ensure_profile(out_path):
    devs = eligible_devices()
    want = {d["id"] for d in devs}
    if not want:
        sys.exit("No enabled iPhone/iPad devices are registered on the developer account.")
    print("Devices to include:")
    for d in devs:
        a = d["attributes"]
        print(f"  - {a['name']} ({a['deviceClass']}, {a['udid']})")
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    chosen = None
    for p in get_all("/v1/profiles?limit=200"):
        a = p["attributes"]
        if not a["name"].startswith(PROFILE_PREFIX) or a["profileType"] != "IOS_APP_ADHOC" or a["profileState"] != "ACTIVE":
            continue
        exp = datetime.datetime.fromisoformat(a["expirationDate"].replace("Z", "+00:00")).replace(tzinfo=None)
        if exp <= now + datetime.timedelta(days=1):
            continue
        if profile_devices(p["id"]) == want and CERT_ID in profile_certs(p["id"]):
            chosen = p
            break
    if chosen:
        print(f"Reusing active profile '{chosen['attributes']['name']}' ({chosen['id']}), it already covers exactly these devices.")
    else:
        name = f"{PROFILE_PREFIX} {datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%d-%H%M%S')}"
        body = {"data": {"type": "profiles", "attributes": {"name": name, "profileType": "IOS_APP_ADHOC"},
                "relationships": {
                    "bundleId": {"data": {"type": "bundleIds", "id": WILDCARD_BUNDLE_RESOURCE}},
                    "certificates": {"data": [{"type": "certificates", "id": CERT_ID}]},
                    "devices": {"data": [{"type": "devices", "id": i} for i in sorted(want)]}}}}
        st, d = call("POST", "/v1/profiles", body)
        if st not in (200, 201):
            sys.exit(f"Creating profile failed: HTTP {st} {json.dumps(d.get('errors', d))[:800]}")
        chosen = d["data"]
        print(f"Created new ad hoc profile '{name}' ({chosen['id']}).")
    st, d = call("GET", f"/v1/profiles/{chosen['id']}")
    content = base64.b64decode(d["data"]["attributes"]["profileContent"])
    open(out_path, "wb").write(content)
    p = parse_profile(content)
    print(f"Profile expires: {p['ExpirationDate']} UTC; devices in profile: {len(p.get('ProvisionedDevices', []))}")
    json.dump({"devices": [{"name": x["attributes"]["name"], "class": x["attributes"]["deviceClass"], "udid": x["attributes"]["udid"]} for x in devs],
               "profile_expires": p["ExpirationDate"].isoformat() + "Z",
               "profile_name": p["Name"]}, open(out_path + ".json", "w"), indent=1)


def register_device(udid, name):
    udid = udid.strip()
    name = name.strip() or "iPhone"
    if not udid:
        sys.exit("No UDID given.")
    for d in get_all("/v1/devices?limit=200"):
        if d["attributes"]["udid"].lower() == udid.lower():
            a = d["attributes"]
            print(f"Device already registered: {a['name']} ({a['deviceClass']}, status {a['status']}). Nothing changed.")
            return
    body = {"data": {"type": "devices", "attributes": {"name": name, "platform": "IOS", "udid": udid}}}
    st, d = call("POST", "/v1/devices", body)
    if st not in (200, 201):
        sys.exit(f"Registering device failed: HTTP {st} {json.dumps(d.get('errors', d))[:800]}")
    a = d["data"]["attributes"]
    print(f"Registered device: {a['name']} ({a.get('deviceClass')}, status {a.get('status')}).")
    print("Note: Apple may enable newly registered devices only after the next membership-year device reset, or after up to 24-72 hours.")


def list_state():
    for kind in ("devices", "certificates", "profiles"):
        items = get_all(f"/v1/{kind}?limit=200")
        print(kind, len(items))
        for x in items:
            a = x["attributes"]
            if kind == "devices":
                print("  ", x["id"], a["name"], a["deviceClass"], a["status"], a["udid"])
            elif kind == "certificates":
                print("  ", x["id"], a["certificateType"], a["expirationDate"], a.get("serialNumber"))
            else:
                print("  ", x["id"], a["name"], a["profileType"], a["profileState"], a["expirationDate"])


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "profile":
        ensure_profile(sys.argv[2])
    elif cmd == "register":
        register_device(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else "")
    elif cmd == "state":
        list_state()
    else:
        sys.exit("usage: asc.py profile OUT | register UDID NAME | state")
