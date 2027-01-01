# IPA Installer

Install page: **https://shotgunghg.github.io/ipa-installs/**

This signs IPA files with your Apple Developer account and puts them on the install page, so you can install them on your iPhone or iPad straight from Safari. No computer, SideStore or VPN is needed, and it does not use the Apple ID sign-in that sideloading apps use.

## Sign a new IPA from your phone

1. Put the unsigned `.ipa` somewhere with a direct public download link. For example, upload it to a GitHub release, or to a file host that gives a direct link. A link to a file in a public GitHub repo also works.
2. Open https://github.com/ShotgunGHG/ipa-installs/actions/workflows/sign-ipa.yml in the GitHub app or in Safari (sign in to GitHub if asked).
3. Tap **Run workflow**, paste the link into **ipa_url**, and tap **Run workflow** again.
4. Wait about a minute until the run shows a green check. Its summary shows the install link.
5. Open https://shotgunghg.github.io/ipa-installs/ in **Safari** and tap **Install** under the new app (it is at the top). Confirm when iOS asks.

If you have no link, you can instead upload the `.ipa` into the `incoming/` folder of this repo (on github.com, open `incoming/`, then **Add file**, **Upload files**, commit). Uploading an `.ipa` there starts signing automatically. Large files are easier to handle with a link.

## Install an app

Open https://shotgunghg.github.io/ipa-installs/ in Safari on the iPhone or iPad and tap **Install**. The app must be opened in Safari, not in another app's built-in browser.

## Register a new device

An app only installs on iPhones and iPads that are registered on your developer account. The devices already registered are included automatically.

1. On the new device, open https://udid.tech in Safari, install the profile it offers (Settings shows "Profile Downloaded", then install it), and note the UDID it shows. You can delete the profile afterwards.
2. Open https://github.com/ShotgunGHG/ipa-installs/actions/workflows/register-device.yml, tap **Run workflow**, enter the **udid** and a **name**, and run it.
3. Run **Sign IPA** again for each app you want on that device. Apps signed earlier do not include the new device until they are signed again.

## Good to know

- Signed apps are valid until **1 January 2028**. After that they need to be signed again (and the signing certificate and profile renewed).
- This repo and the install page are public: **anyone who has the links can download the signed apps**. They only install on your registered devices, but do not share links to apps you want to keep private.
- Only signed IPAs belong in this repo. Do not commit unsigned IPAs permanently or any keys or passwords.
