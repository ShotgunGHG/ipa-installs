#!/usr/bin/env python3
"""Print JSON info about the main app in an IPA: bundle id, name, version."""
import sys, zipfile, plistlib, json, re

z = zipfile.ZipFile(sys.argv[1])
apps = sorted({n.split("/")[1] for n in z.namelist() if n.startswith("Payload/") and len(n.split("/")) > 2 and n.split("/")[1].endswith(".app")})
if not apps:
    sys.exit("No Payload/*.app found in the IPA.")
app = apps[0]
pl = plistlib.loads(z.read(f"Payload/{app}/Info.plist"))
nested = sorted({"/".join(n.split("/")[:4]) for n in z.namelist() if re.match(r"Payload/[^/]+\.app/(PlugIns/[^/]+\.appex|Watch/[^/]+\.app|Frameworks/[^/]+\.(framework|dylib))/", n)})
icon = None
for n in z.namelist():
    if n.startswith(f"Payload/{app}/") and n.lower().endswith(".png") and "appicon" in n.lower() and n.count("/") == 2:
        icon = n
        break
print(json.dumps({
    "app_dir": app,
    "bundle_id": pl.get("CFBundleIdentifier"),
    "name": pl.get("CFBundleDisplayName") or pl.get("CFBundleName") or app[:-4],
    "version": str(pl.get("CFBundleShortVersionString", "")),
    "build": str(pl.get("CFBundleVersion", "")),
    "min_os": str(pl.get("MinimumOSVersion", "")),
    "nested": nested,
    "icon": icon,
}, indent=1))
