#!/usr/bin/env bash
# Codesign, notarize, staple, and package MusicUploader.app into a DMG ready
# for direct distribution outside the Mac App Store.
#
# Required env vars:
#   DEVELOPER_ID_APP   "Developer ID Application: Your Name (TEAMID)"
#   APPLE_ID           Apple ID email registered with the dev account
#   APPLE_TEAM_ID      10-char team ID (e.g. ABCD123456)
#   APPLE_APP_PASSWORD App-specific password generated at appleid.apple.com
#
# Usage:
#   bash scripts/build_app.sh               # produces dist/MusicUploader.app
#   bash scripts/sign_and_notarize.sh       # signs + notarizes + makes DMG
#
# Result:
#   dist/MusicUploader.app    (signed, notarized, stapled)
#   dist/MusicUploader.dmg    (signed, notarized, stapled — distribute this)
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

APP="dist/MusicUploader.app"
DMG="dist/MusicUploader.dmg"
ENTITLEMENTS="packaging/entitlements.plist"

# ── prerequisites ───────────────────────────────────────────────────

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "ERROR: codesign + notarytool require macOS" >&2
    exit 1
fi

if [[ ! -d "$APP" ]]; then
    echo "ERROR: $APP not found. Run scripts/build_app.sh first." >&2
    exit 1
fi

: "${DEVELOPER_ID_APP:?set DEVELOPER_ID_APP env var (\"Developer ID Application: Your Name (TEAMID)\")}"
: "${APPLE_ID:?set APPLE_ID env var}"
: "${APPLE_TEAM_ID:?set APPLE_TEAM_ID env var}"
: "${APPLE_APP_PASSWORD:?set APPLE_APP_PASSWORD env var (app-specific password)}"

# ── 0. Strip extended attributes ────────────────────────────────────
#
# iCloud Drive, AirDrop, browsers and Finder all add xattrs like
# com.apple.metadata, com.apple.quarantine, com.apple.FinderInfo. codesign
# refuses to sign anything with a resource fork or FinderInfo, hence the
# "resource fork, Finder information, or similar detritus not allowed"
# error. Building inside iCloud Drive triggers this every time.

echo "→ stripping extended attributes from the bundle"
xattr -cr "$APP"

# ── 1. Codesign every nested binary, deepest-first ──────────────────
#
# Apple requires every native executable, dylib, .so, and framework inside
# the bundle to be signed with the hardened runtime *before* the outer .app
# is signed. `codesign --deep` is documented as discouraged for notarization,
# so we walk the tree manually.

echo "→ signing nested binaries"
sign_one() {
    codesign --force \
             --options runtime \
             --timestamp \
             --sign "$DEVELOPER_ID_APP" \
             "$1" >/dev/null 2>&1 || {
        echo "   FAILED: $1" >&2
        codesign --force --options runtime --timestamp --sign "$DEVELOPER_ID_APP" "$1"
    }
}

# Mach-O binaries: dylibs, .so extension modules, executables
while IFS= read -r f; do
    file -b "$f" 2>/dev/null | grep -qE 'Mach-O|dylib|bundle' && sign_one "$f"
done < <(find "$APP" -type f \( -name '*.dylib' -o -name '*.so' -o -name 'ffmpeg' -o -name 'ffprobe' -o -perm -u+x \))

# Frameworks: sign innermost-out
while IFS= read -r f; do
    sign_one "$f"
done < <(find "$APP" -type d -name '*.framework' | awk '{ print length, $0 }' | sort -rn | cut -d' ' -f2-)

# ── 2. Sign the outer app bundle with entitlements ──────────────────

echo "→ signing $APP with entitlements"
codesign --force \
         --options runtime \
         --timestamp \
         --entitlements "$ENTITLEMENTS" \
         --sign "$DEVELOPER_ID_APP" \
         "$APP"

echo "→ verifying signature"
codesign --verify --deep --strict --verbose=2 "$APP"

# ── 3. Submit to Apple notary service ───────────────────────────────

ZIP="dist/MusicUploader-for-notary.zip"
echo "→ zipping for notarization"
rm -f "$ZIP"
ditto -c -k --keepParent "$APP" "$ZIP"

echo "→ submitting to notary (this can take 1–10 min)"
xcrun notarytool submit "$ZIP" \
    --apple-id "$APPLE_ID" \
    --team-id "$APPLE_TEAM_ID" \
    --password "$APPLE_APP_PASSWORD" \
    --wait

rm -f "$ZIP"

# ── 4. Staple the notarization ticket onto the bundle ───────────────

echo "→ stapling ticket"
xcrun stapler staple "$APP"
xcrun stapler validate "$APP"

# ── 5. Build the DMG ────────────────────────────────────────────────

echo "→ creating $DMG"
rm -f "$DMG"
hdiutil create \
    -volname MusicUploader \
    -srcfolder "$APP" \
    -ov \
    -format UDZO \
    "$DMG"

# Sign + notarize the DMG too so Gatekeeper trusts it on first download.
echo "→ signing DMG"
codesign --force --sign "$DEVELOPER_ID_APP" --timestamp "$DMG"

echo "→ notarizing DMG"
xcrun notarytool submit "$DMG" \
    --apple-id "$APPLE_ID" \
    --team-id "$APPLE_TEAM_ID" \
    --password "$APPLE_APP_PASSWORD" \
    --wait

xcrun stapler staple "$DMG"
xcrun stapler validate "$DMG"

echo
echo "✓ Distribution-ready: $DMG"
echo "  Upload it anywhere; macOS Gatekeeper will accept it on any Mac."
