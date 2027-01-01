#!/usr/bin/env python3
"""Regenerate index.html of the install site from apps.json (newest first, phone friendly)."""
import json, os, sys, html, datetime
from urllib.parse import quote

site = sys.argv[1]
base = "https://shotgunghg.github.io/ipa-installs"
apps = json.load(open(os.path.join(site, "apps.json"))) if os.path.exists(os.path.join(site, "apps.json")) else []


def parse_utc(s):
    try:
        return datetime.datetime.strptime(s.replace(" UTC", ""), "%Y-%m-%d %H:%M").replace(tzinfo=datetime.timezone.utc)
    except Exception:
        return datetime.datetime.min.replace(tzinfo=datetime.timezone.utc)


def vienna(dt):
    # Europe/Vienna without needing tzdata: CET (UTC+1), CEST (UTC+2) from last Sunday of March to last Sunday of October
    y = dt.year
    def last_sunday(month):
        d = datetime.datetime(y, month, 31, 1, tzinfo=datetime.timezone.utc)
        return d - datetime.timedelta(days=(d.weekday() + 1) % 7)
    off = 2 if last_sunday(3) <= dt < last_sunday(10) else 1
    return (dt + datetime.timedelta(hours=off)).strftime("%d.%m.%Y %H:%M")


apps = sorted(apps, key=lambda a: parse_utc(a.get("signed_at", "")), reverse=True)
seen = set()
cards = []
for n, a in enumerate(apps):
    d = a["dir"]
    manifest = f"{base}/apps/{d}/manifest.plist"
    link = "itms-services://?action=download-manifest&url=" + quote(manifest, safe="")
    icon = f'<img class="icon" src="apps/{html.escape(d)}/icon.png" alt="">' if a.get("icon") else '<div class="icon ph"></div>'
    older = a["bundle_id"] in seen
    seen.add(a["bundle_id"])
    tag = '<span class="tag old">Older build</span>' if older else ('<span class="tag new">Newest</span>' if n == 0 else "")
    when = vienna(parse_utc(a.get("signed_at", "")))
    until = html.escape((a.get("profile_expires") or "")[:10])
    try:
        until = datetime.date.fromisoformat(until).strftime("%d.%m.%Y")
    except Exception:
        pass
    ndev = len(a.get("devices", []))
    cards.append(f'''<div class="card{' older' if older else ''}">
  <div class="row">
    {icon}
    <div class="meta">
      <div class="name">{html.escape(a["name"])} {tag}</div>
      <div class="sub">Version {html.escape(a.get("version") or a.get("build") or "")} &middot; {a.get("size_mb", "")} MB</div>
      <div class="sub">Signed {html.escape(when)} &middot; valid until {until}</div>
      <div class="sub">{html.escape(a["bundle_id"])} &middot; {ndev} registered devices</div>
    </div>
  </div>
  <a class="btn{' secondary' if older else ''}" href="{html.escape(link)}">Install</a>
</div>''')
body = "\n".join(cards) if cards else '<p class="empty">No signed apps yet.</p>'
page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>IPA Installer</title>
<style>
  * {{ box-sizing: border-box; -webkit-tap-highlight-color: transparent; }}
  body {{ font-family: -apple-system, system-ui, sans-serif; background: #f2f2f7; margin: 0; padding: 16px 14px calc(24px + env(safe-area-inset-bottom)); color: #111; }}
  main {{ max-width: 560px; margin: 0 auto; }}
  h1 {{ font-size: 30px; margin: 10px 4px 4px; }}
  .lead {{ font-size: 15px; color: #555; margin: 0 4px 16px; line-height: 1.4; }}
  .card {{ background: #fff; border-radius: 18px; padding: 16px; margin-bottom: 14px; box-shadow: 0 1px 3px rgba(0,0,0,.08); }}
  .card.older {{ opacity: .85; }}
  .row {{ display: flex; align-items: center; gap: 14px; }}
  .icon {{ width: 64px; height: 64px; border-radius: 14px; flex: none; object-fit: cover; }}
  .ph {{ background: #d1d1d6; }}
  .meta {{ flex: 1; min-width: 0; }}
  .name {{ font-size: 20px; font-weight: 600; }}
  .sub {{ font-size: 13px; color: #666; margin-top: 2px; overflow-wrap: anywhere; }}
  .tag {{ font-size: 12px; font-weight: 600; padding: 2px 8px; border-radius: 10px; vertical-align: middle; margin-left: 4px; }}
  .tag.new {{ background: #e3f6e8; color: #1d7a36; }}
  .tag.old {{ background: #ececf0; color: #666; }}
  .btn {{ display: block; width: 100%; margin-top: 14px; background: #007aff; color: #fff; text-decoration: none; text-align: center; font-weight: 700; font-size: 21px; padding: 16px 20px; border-radius: 14px; }}
  .btn:active {{ opacity: .7; }}
  .btn.secondary {{ background: #e5e5ea; color: #007aff; }}
  .hint {{ font-size: 14px; color: #555; margin: 18px 4px; line-height: 1.45; }}
  .empty {{ margin: 20px 4px; }}
  @media (prefers-color-scheme: dark) {{
    body {{ background: #000; color: #fff; }} .card {{ background: #1c1c1e; }}
    .sub, .hint, .lead {{ color: #aaa; }} .btn.secondary {{ background: #2c2c2e; color: #0a84ff; }}
    .tag.new {{ background: #123d1f; color: #5fd97f; }} .tag.old {{ background: #2c2c2e; color: #aaa; }}
  }}
</style>
</head>
<body>
<main>
<h1>IPA Installer</h1>
<p class="lead">Tap Install under an app. The newest build is at the top.</p>
{body}
<p class="hint">Open this page in <b>Safari</b> on your iPhone or iPad and tap Install, then confirm. If nothing happens, make sure you are in Safari and not inside another app's browser.<br>
To sign a new IPA, run <b>Sign IPA</b> under Actions in the <a href="https://github.com/ShotgunGHG/ipa-installs/actions/workflows/sign-ipa.yml">ipa-installs repository</a>.</p>
</main>
</body>
</html>
'''
open(os.path.join(site, "index.html"), "w").write(page)
print("index.html written with", len(apps), "apps")
