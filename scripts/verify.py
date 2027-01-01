#!/usr/bin/env python3
"""Check a signed app folder: embedded profile, expiry, devices, signature present."""
import sys, os, plistlib, glob, subprocess

root = sys.argv[1]
apps = glob.glob(os.path.join(root, "Payload", "*.app"))
assert apps, "no app"
app = apps[0]
prof = open(os.path.join(app, "embedded.mobileprovision"), "rb").read()
p = plistlib.loads(prof[prof.index(b"<?xml"):prof.index(b"</plist>") + 8])
info = plistlib.load(open(os.path.join(app, "Info.plist"), "rb"))
print("Bundle ID:", info.get("CFBundleIdentifier"))
print("Profile:", p["Name"])
print("Profile expires:", p["ExpirationDate"], "UTC")
print("Team:", p.get("TeamIdentifier"), p.get("TeamName"))
print("get-task-allow:", p["Entitlements"].get("get-task-allow"))
print("Devices in profile:")
for d in p.get("ProvisionedDevices", []):
    print("  -", d)
for c in p.get("DeveloperCertificates", []):
    r = subprocess.run(["openssl", "x509", "-inform", "DER", "-noout", "-subject", "-enddate"], input=c, capture_output=True)
    print(r.stdout.decode().strip())
exe = os.path.join(app, info["CFBundleExecutable"])
r = subprocess.run(["zsign", exe], capture_output=True, text=True)
out = r.stdout + r.stderr
sig_lines = [l for l in out.splitlines() if "SignLength:" in l]
for line in out.splitlines():
    if "SignLength" in line or "SubjectCN" in line or "TeamId" in line:
        print(line.strip())
assert os.path.isdir(os.path.join(app, "_CodeSignature")), "missing _CodeSignature"
sig_ok = bool(sig_lines) and not any(l.split("SignLength:")[1].strip().startswith("0 ") for l in sig_lines)
print("Code signature present:", sig_ok)
for dirpath, dirnames, filenames in os.walk(app):
    for d in dirnames:
        if d.endswith((".appex", ".framework")) or (d.endswith(".app")):
            sub = os.path.join(dirpath, d)
            print("Nested bundle:", os.path.relpath(sub, app), "profile:", os.path.exists(os.path.join(sub, "embedded.mobileprovision")), "signed:", os.path.isdir(os.path.join(sub, "_CodeSignature")))
    for f in filenames:
        if f.endswith(".dylib"):
            print("Nested dylib:", os.path.relpath(os.path.join(dirpath, f), app))
if not sig_ok:
    sys.exit("Signature check failed")
