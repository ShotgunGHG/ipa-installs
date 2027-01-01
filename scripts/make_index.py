#!/usr/bin/env python3
"""Regenerate index.html of the install site from apps.json."""
import json, os, sys, html
from urllib.parse import quote

site = sys.argv[1]
base = "https://shotgunghg.github.io/ipa-installs"
apps = json.load(open(os.path.join(site, "apps.json"))) if os.path.exists(os.path.join(site, "apps.json")) else []
cards = []
for a in apps:
    d = a["dir"]
    manifest = f"{base}/apps/{d}/manifest.plist"
    link = "itms-services://?action=download-manifest&url=" + quote(manifest, safe="")
    icon = f'<img class="icon" src="apps/{html.escape(d)}/icon.png" alt="">' if a.get("icon") else '<div class="icon ph"></div>'
    devs = ", ".join(html.escape(x) for x in a.get("devices", []))
    cards.append(f'''<div class="card">
  {icon}
  <div class="meta">
    <div class="name">{html.escape(a["name"])}</div>
    <div class="sub">{html.escape(a["bundle_id"])} &middot; Version {html.escape(a.get("version") or a.get("build") or "")} &middot; {a.get("size_mb", "")} MB</div>
    <div class="sub">Signed {html.escape(a["signed_at"])} &middot; valid until {html.escape(a["profile_expires"][:10])}</div>
    <div class="sub">Devices: {devs}</div>
  </div>
  <a class="btn" href="{html.escape(link)}">Install</a>
</div>''')
body = "\n".join(cards) if cards else '<p class="empty">No signed apps yet.</p>'
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>IPA Installer</title>
<style>
  body {{ font-family: -apple-system, system-ui, sans-serif; background: #f2f2f7; margin: 0; padding: 20px; color: #111; }}
  h1 {{ font-size: 28px; margin: 8px 4px 16px; }}
  .card {{ display: flex; align-items: center; gap: 14px; background: #fff; border-radius: 16px; padding: 14px; margin-bottom: 12px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
  .icon {{ width: 64px; height: 64px; border-radius: 14px; flex: none; object-fit: cover; }}
  .ph {{ background: #d1d1d6; }}
  .meta {{ flex: 1; min-width: 0; }}
  .name {{ font-size: 19px; font-weight: 600; }}
  .sub {{ font-size: 13px; color: #666; margin-top: 2px; overflow-wrap: anywhere; }}
  .btn {{ flex: none; background: #007aff; color: #fff; text-decoration: none; font-weight: 600; font-size: 18px; padding: 12px 22px; border-radius: 22px; }}
  .hint {{ font-size: 14px; color: #555; margin: 18px 4px; line-height: 1.4; }}
  @media (prefers-color-scheme: dark) {{ body {{ background: #000; color: #fff; }} .card {{ background: #1c1c1e; }} .sub, .hint {{ color: #aaa; }} }}
</style>
</head>
<body>
<h1>IPA Installer</h1>
{body}
<p class="hint">Open this page in Safari on your iPhone or iPad and tap Install. If iOS asks, confirm the installation. The newest build of each app is at the top.</p>
</body>
</html>
'''
open(os.path.join(site, "index.html"), "w").write(page)
print("index.html written with", len(apps), "apps")
