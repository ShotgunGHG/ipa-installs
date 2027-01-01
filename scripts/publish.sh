#!/usr/bin/env bash
# Publishes the signed IPA, manifest and install page to the public repo ShotgunGHG/ipa-installs (GitHub Pages).
set -euo pipefail
SITE="https://shotgunghg.github.io/ipa-installs"
PUB=/tmp/ipa-installs
rm -rf "$PUB"
if [ "${GITHUB_REPOSITORY:-}" = "ShotgunGHG/ipa-installs" ]; then
  git clone -q "https://x-access-token:${GITHUB_TOKEN}@github.com/ShotgunGHG/ipa-installs.git" "$PUB"
elif [ -n "${INSTALLS_DEPLOY_KEY:-}" ]; then
  mkdir -p ~/.ssh && chmod 700 ~/.ssh
  printf '%s\n' "$INSTALLS_DEPLOY_KEY" > ~/.ssh/ipa_installs_deploy
  chmod 600 ~/.ssh/ipa_installs_deploy
  ssh-keyscan -t ed25519 github.com >> ~/.ssh/known_hosts 2>/dev/null
  GIT_SSH_COMMAND="ssh -i ~/.ssh/ipa_installs_deploy -o IdentitiesOnly=yes" git clone -q git@github.com:ShotgunGHG/ipa-installs.git "$PUB"
  export GIT_SSH_COMMAND="ssh -i ~/.ssh/ipa_installs_deploy -o IdentitiesOnly=yes"
else
  echo "::error::No way to publish: add the INSTALLS_DEPLOY_KEY secret (deploy key with write access to ShotgunGHG/ipa-installs)."
  exit 1
fi

STAMP=$(date -u +%Y%m%d-%H%M%S)
DIR="apps/${SLUG}-${STAMP}"
mkdir -p "$PUB/$DIR"
cp work/signed.ipa "$PUB/$DIR/${SLUG}.ipa"

python3 - "$PUB/$DIR" "$SITE/$DIR" <<'EOF'
import json, sys, os, plistlib, zipfile, datetime
from xml.sax.saxutils import escape
outdir, base = sys.argv[1], sys.argv[2]
info = json.load(open("work/info.json"))
slug = os.path.basename(outdir).rsplit("-", 2)[0]
ipa_name = [f for f in os.listdir(outdir) if f.endswith(".ipa")][0]
icon_url = ""
if info.get("icon"):
    try:
        data = zipfile.ZipFile("work/signed.ipa").read(info["icon"])
        open(os.path.join(outdir, "icon.png"), "wb").write(data)
        if b"CgBI" in data[:40]:
            import subprocess
            try:
                import PIL  # noqa: F401
            except ImportError:
                subprocess.run(["python3", "-m", "pip", "install", "-q", "--disable-pip-version-check", "pillow"], check=False)
            rc = subprocess.run(["python3", "scripts/cgbi_to_png.py", os.path.join(outdir, "icon.png"), os.path.join(outdir, "icon.png")]).returncode
            print("Icon converted from Apple CgBI format:", rc == 0)
        icon_url = base + "/icon.png"
    except Exception:
        pass
manifest = f'''<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
	<key>items</key>
	<array>
		<dict>
			<key>assets</key>
			<array>
				<dict>
					<key>kind</key>
					<string>software-package</string>
					<key>url</key>
					<string>{escape(base + "/" + ipa_name)}</string>
				</dict>
''' + (f'''				<dict>
					<key>kind</key>
					<string>display-image</string>
					<key>url</key>
					<string>{escape(icon_url)}</string>
				</dict>
				<dict>
					<key>kind</key>
					<string>full-size-image</string>
					<key>url</key>
					<string>{escape(icon_url)}</string>
				</dict>
''' if icon_url else "") + f'''			</array>
			<key>metadata</key>
			<dict>
				<key>bundle-identifier</key>
				<string>{escape(info["bundle_id"])}</string>
				<key>bundle-version</key>
				<string>{escape(info["version"] or info["build"] or "1")}</string>
				<key>kind</key>
				<string>software</string>
				<key>title</key>
				<string>{escape(info["name"])}</string>
			</dict>
		</dict>
	</array>
</dict>
</plist>
'''
open(os.path.join(outdir, "manifest.plist"), "w").write(manifest)
plistlib.loads(manifest.encode())

prof = json.load(open("work/profile.mobileprovision.json"))
apps_json = os.path.join(os.path.dirname(os.path.dirname(outdir)), "apps.json")
apps = json.load(open(apps_json)) if os.path.exists(apps_json) else []
apps.insert(0, {
    "name": info["name"],
    "bundle_id": info["bundle_id"],
    "version": info["version"],
    "build": info["build"],
    "signed_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    "dir": os.path.basename(outdir),
    "ipa": ipa_name,
    "icon": bool(icon_url),
    "size_mb": round(os.path.getsize(os.path.join(outdir, ipa_name)) / 1048576, 1),
    "profile_expires": prof["profile_expires"],
    "devices": [d["name"] for d in prof["devices"]],
})
json.dump(apps, open(apps_json, "w"), indent=1, ensure_ascii=False)
EOF

python3 scripts/make_index.py "$PUB"
touch "$PUB/.nojekyll"

cd "$PUB"
git config user.name "ipa-installer"
git config user.email "ipa-installer@users.noreply.github.com"
git add -A
if git diff --cached --quiet; then echo "Nothing to publish"; exit 0; fi
git commit -q -m "Publish signed ${SLUG} (${STAMP})"
for i in 1 2 3; do
  git pull -q --rebase origin main && git push -q origin HEAD:main && break
  sleep 5
done

MANIFEST="$SITE/$DIR/manifest.plist"
LINK="itms-services://?action=download-manifest&url=$MANIFEST"
{
  echo "## Install page"
  echo "$SITE/"
  echo ""
  echo "## Direct install link (open in Safari on the iPhone)"
  echo "$LINK"
  echo ""
  echo "Manifest: $MANIFEST"
  echo "IPA: $SITE/$DIR/${SLUG}.ipa"
} >> "${GITHUB_STEP_SUMMARY:-/dev/null}"
echo "INSTALL PAGE: $SITE/"
echo "INSTALL LINK: $LINK"
