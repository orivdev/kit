#!/bin/bash
# Builds a notarized Developer ID release of an Oriv Mac app: archive, export, verify, notarize,
# staple, DMG, Sparkle signature and feed entry. Run it through the app's own scripts/release.sh,
# which resolves the pinned OrivKit and runs this copy of the script from it.
#
# usage: release-mac.sh <config> [--verify-only | --publish]
#   (default)      stop after the DMG and the feed entry; publish by hand (see the app's docs)
#   --verify-only  archive, export and run every check, then stop: no notarization, DMG or feed
#   --publish      also tag the commit, push the tag and create the GitHub release with the DMG
#
# Needs, on the release Mac:
#   - ORIV_DEVELOPMENT_TEAM: the Developer ID team. Read from the environment, never written down.
#   - a "Developer ID Application" certificate for that team in the login keychain;
#   - a notarytool keychain profile, ORIV_NOTARY_PROFILE (default "oriv-notary");
#   - Sparkle's EdDSA private key in the login keychain.
#
# The config (bash) is the app's Config/release.env. Required:
#   APP_NAME            "Oriv Pulse": feed and release titles
#   APP_BUNDLE          "Oriv Pulse.app": the exported app's file name
#   PROJECT, SCHEME, CONFIGURATION, EXPORT_OPTIONS
#   DMG_NAME            file name with {version}, e.g. "OrivPulse-{version}.dmg"
#   FEED_URL            the SUFeedURL the build must contain
#   FEED_LINK           the feed's channel link, e.g. https://oriv.dev/pulse/
#   FEED_FILE           the feed to add the release to
#   RELEASES_REPO       GitHub repo for releases, e.g. orivdev/pulse
#   ENTITLEMENTS        "none" (no entitlements at all) or "sandbox-icloud" (App Sandbox on and
#                       production iCloud). get-task-allow is refused either way.
#   KIT_MANIFESTS       array of files that may reference orivdev/kit; each must pin an exact version
#   CHANGELOG           changelog whose "## <version>" section becomes the release notes, both in
#                       the update window (embedded in the feed) and on the GitHub release
# Optional:
#   ARCHIVE_ARGS        array of extra xcodebuild archive arguments
#   EXPORT_ARGS         array of extra xcodebuild -exportArchive arguments
#   PREPARE             command run first, e.g. "xcodegen generate && (cd Packages/X && swift test)"
#   PRERELEASE=1        publish as a GitHub prerelease
#   RELEASE_TITLE       GitHub release title with {version} (default "<APP_NAME> {version}")
#   NEXT_STEPS          extra instructions printed after publishing
set -euo pipefail

config="${1:?usage: release-mac.sh <config> [--verify-only | --publish]}"
mode="${2:-}"
[[ -z "$mode" || "$mode" == --verify-only || "$mode" == --publish ]] || { echo "Unknown option $mode" >&2; exit 2; }
tools="$(cd "$(dirname "$0")" && pwd)"
ARCHIVE_ARGS=(); EXPORT_ARGS=(); PREPARE=""; PRERELEASE=0; RELEASE_TITLE=""; NEXT_STEPS=""
# shellcheck source=/dev/null
source "$config"
for name in APP_NAME APP_BUNDLE PROJECT SCHEME CONFIGURATION EXPORT_OPTIONS DMG_NAME FEED_URL FEED_LINK FEED_FILE RELEASES_REPO ENTITLEMENTS CHANGELOG; do
  [[ -n "${!name:-}" ]] || { echo "$config doesn't set $name." >&2; exit 2; }
done
declare -p KIT_MANIFESTS >/dev/null 2>&1 || { echo "$config doesn't set KIT_MANIFESTS." >&2; exit 2; }
[[ "$ENTITLEMENTS" == none || "$ENTITLEMENTS" == sandbox-icloud ]] || { echo "ENTITLEMENTS must be none or sandbox-icloud." >&2; exit 2; }
: "${ORIV_DEVELOPMENT_TEAM:?Set ORIV_DEVELOPMENT_TEAM to the Developer ID team}"
profile="${ORIV_NOTARY_PROFILE:-oriv-notary}"

field() { awk -v key="$1:" '$1 == key {gsub(/["'\'']/, "", $2); print $2; exit}' project.yml; }
version=$(field MARKETING_VERSION)
build=$(field CURRENT_PROJECT_VERSION)
[[ "$version" =~ ^[0-9]+(\.[0-9]+){1,2}$ && "$build" =~ ^[0-9]+$ ]] || { echo "Couldn't read the version from project.yml." >&2; exit 1; }
tag="v$version"
[[ -f "$CHANGELOG" ]] || { echo "No changelog at $CHANGELOG." >&2; exit 1; }
python3 -I "$tools/update-appcast.py" --changelog "$CHANGELOG" --version "$version" > /dev/null \
  || { echo "Add a \"## $version\" section to $CHANGELOG first; it becomes the release notes." >&2; exit 1; }
dmg_name="${DMG_NAME//\{version\}/$version}"
log() { printf '\n== %s\n' "$*"; }

log "Check the checkout"
[[ -z "$(git status --porcelain)" ]] || { echo "Commit or stash your changes first; a release must match a commit." >&2; exit 1; }
for manifest in "${KIT_MANIFESTS[@]}"; do
  [[ -f "$manifest" ]] || { echo "KIT_MANIFESTS lists $manifest, which doesn't exist." >&2; exit 1; }
  if grep -Eiq 'orivkit|orivdev/kit' "$manifest"; then
    grep -Eq 'exactVersion: *"?[0-9]+\.[0-9]+\.[0-9]+|exact: *"[0-9]+\.[0-9]+\.[0-9]+"|"version" *: *"[0-9]+\.[0-9]+\.[0-9]+"' "$manifest" \
      && ! grep -Eq '\.package\(path: *"[^"]*[Oo]riv[Kk]it|path: */[^ ]*OrivKit' "$manifest" \
      || { echo "$manifest must pin orivdev/kit to an exact tagged version, not a local checkout." >&2; exit 1; }
  fi
done
if [[ "$mode" == --verify-only ]]; then
  out="build/release-check/$version-$(date +%Y%m%d-%H%M%S)"
else
  out="build/release/$version"
  [[ ! -e "$out" ]] || { echo "$out already exists. Remove it, or bump the version." >&2; exit 1; }
  ! git rev-parse -q --verify "refs/tags/$tag" >/dev/null \
    || { echo "Tag $tag already exists. Bump MARKETING_VERSION and CURRENT_PROJECT_VERSION first." >&2; exit 1; }
  [[ -f "$FEED_FILE" ]] || { echo "No feed at $FEED_FILE." >&2; exit 1; }
fi
derived="build/release/DerivedData"
mkdir -p "$out"

identity=$(security find-identity -v -p codesigning | awk -v team="($ORIV_DEVELOPMENT_TEAM)" '/"Developer ID Application:/ && index($0, team) {print $2; exit}')
[[ -n "$identity" ]] || { echo "No Developer ID Application certificate for this team in the keychain." >&2; exit 1; }

if [[ -n "$PREPARE" ]]; then
  log "Prepare"
  (eval "$PREPARE") > "$out/prepare.log" 2>&1 || { tail -30 "$out/prepare.log"; exit 1; }
fi

log "Archive $APP_NAME $version ($build)"
xcodebuild -project "$PROJECT" -scheme "$SCHEME" -configuration "$CONFIGURATION" \
  -destination 'generic/platform=macOS' -derivedDataPath "$derived" -archivePath "$out/App.xcarchive" \
  DEVELOPMENT_TEAM="$ORIV_DEVELOPMENT_TEAM" ARCHS='arm64 x86_64' ONLY_ACTIVE_ARCH=NO OTHER_CODE_SIGN_FLAGS=--timestamp \
  ${ARCHIVE_ARGS[@]+"${ARCHIVE_ARGS[@]}"} archive > "$out/archive.log" 2>&1 || { tail -30 "$out/archive.log"; exit 1; }

log "Export with Developer ID"
options="$out/ExportOptions.plist"
cp "$EXPORT_OPTIONS" "$options"
plutil -replace teamID -string "$ORIV_DEVELOPMENT_TEAM" "$options"
xcodebuild -exportArchive -archivePath "$out/App.xcarchive" -exportPath "$out/export" -exportOptionsPlist "$options" \
  ${EXPORT_ARGS[@]+"${EXPORT_ARGS[@]}"} > "$out/export.log" 2>&1 || { tail -30 "$out/export.log"; exit 1; }
rm "$options"
app="$out/export/$APP_BUNDLE"
[[ -d "$app" ]] || { echo "The export has no $APP_BUNDLE." >&2; exit 1; }

log "Verify signature, entitlements, update feed, version and architectures"
codesign --verify --deep --strict "$app"
# Capture first: with pipefail, grep -q closing the pipe early would fail codesign's exit status.
signing=$(codesign -dvv "$app" 2>&1)
grep -q '^Authority=Developer ID Application' <<<"$signing" || { echo "Not signed with Developer ID." >&2; exit 1; }
grep -q 'flags=.*runtime' <<<"$signing" || { echo "Hardened Runtime is off." >&2; exit 1; }
codesign -d --entitlements :- "$app" > "$out/entitlements.plist" 2>/dev/null || true
python3 -I - "$out/entitlements.plist" "$ENTITLEMENTS" <<'PY'
import plistlib, sys
path, policy = sys.argv[1], sys.argv[2]
data = open(path, 'rb').read()
entitlements = plistlib.loads(data) if data.strip() else {}
problems = []
if entitlements.get('com.apple.security.get-task-allow'):
    problems.append('get-task-allow is on (debug signing)')
if policy == 'none' and entitlements:
    problems.append('expected no entitlements, found ' + ', '.join(sorted(entitlements)))
if policy == 'sandbox-icloud':
    if entitlements.get('com.apple.security.app-sandbox') is not True: problems.append('App Sandbox is off')
    if entitlements.get('com.apple.developer.icloud-container-environment') != 'Production': problems.append('iCloud is not Production')
if problems: raise SystemExit('Entitlements: ' + '; '.join(problems))
PY
[[ "$(plutil -extract SUFeedURL raw "$app/Contents/Info.plist")" == "$FEED_URL" ]] || { echo "The update feed URL isn't $FEED_URL." >&2; exit 1; }
[[ "$(plutil -extract CFBundleVersion raw "$app/Contents/Info.plist")" == "$build" ]] \
  || { echo "The built CFBundleVersion doesn't match project.yml." >&2; exit 1; }
[[ "$(plutil -extract CFBundleShortVersionString raw "$app/Contents/Info.plist")" == "$version" ]] \
  || { echo "The built version doesn't match project.yml." >&2; exit 1; }
executable=$(plutil -extract CFBundleExecutable raw "$app/Contents/Info.plist")
archs=$(lipo -archs "$app/Contents/MacOS/$executable")
[[ " $archs " == *" x86_64 "* && " $archs " == *" arm64 "* ]] || { echo "The app isn't universal ($archs)." >&2; exit 1; }
echo "OK: Developer ID, Hardened Runtime, entitlements ($ENTITLEMENTS), feed, $version ($build), $archs"

if [[ "$mode" == --verify-only ]]; then
  echo
  echo "Verified without notarizing: $app"
  exit 0
fi

notarize() {
  local file="$1" result id
  result=$(xcrun notarytool submit "$file" --keychain-profile "$profile" --wait --output-format json)
  if [[ "$(python3 -I -c 'import json,sys; print(json.load(sys.stdin)["status"])' <<<"$result")" != "Accepted" ]]; then
    id=$(python3 -I -c 'import json,sys; print(json.load(sys.stdin)["id"])' <<<"$result")
    xcrun notarytool log "$id" --keychain-profile "$profile" >&2 || true
    echo "Notarization was not accepted for $file." >&2; exit 1
  fi
}

log "Notarize the app"
ditto -c -k --keepParent "$app" "$out/App.zip"
notarize "$out/App.zip"
xcrun stapler staple "$app"
rm "$out/App.zip"
spctl --assess --type execute "$app"

log "Build, sign and notarize the DMG"
stage=$(mktemp -d "$PWD/build/dmg.XXXXXX")
trap 'rm -rf "$stage"' EXIT
ditto "$app" "$stage/$APP_BUNDLE"
ln -s /Applications "$stage/Applications"
dmg="$out/$dmg_name"
hdiutil create -volname "$APP_NAME $version" -srcfolder "$stage" -format UDZO "$dmg" > /dev/null
codesign --sign "$identity" --timestamp "$dmg"
notarize "$dmg"
xcrun stapler staple "$dmg"
spctl --assess --type open --context context:primary-signature "$dmg"
shasum -a 256 "$dmg" | sed "s#  .*#  $dmg_name#" > "$dmg.sha256"

log "Sign the update for Sparkle and add it to the feed"
signature=$("$derived/SourcePackages/artifacts/sparkle/Sparkle/bin/sign_update" "$dmg")
python3 -I "$tools/update-appcast.py" --appcast "$FEED_FILE" --app-name "$APP_NAME" --link "$FEED_LINK" \
  --version "$version" --build "$build" --url "https://github.com/$RELEASES_REPO/releases/download/$tag/$dmg_name" \
  --signature "$signature" --notes-from "$CHANGELOG" \
  --notes-base "https://github.com/$RELEASES_REPO/blob/$tag/$(dirname "$CHANGELOG")/" \
  --history "https://github.com/$RELEASES_REPO/releases/tag/$tag"

echo
echo "Ready: $dmg"
echo "       $FEED_FILE now lists $version ($build)."
if [[ "$mode" == --publish ]]; then
  log "Publish GitHub release $tag"
  notes=$(python3 -I "$tools/update-appcast.py" --changelog "$CHANGELOG" --version "$version")
  git tag "$tag" && git push origin "$tag"
  default_title="$APP_NAME {version}"
  title="${RELEASE_TITLE:-$default_title}"
  flags=(--verify-tag --title "${title//\{version\}/$version}" --notes "$notes")
  [[ "$PRERELEASE" == 1 ]] && flags+=(--prerelease)
  gh release create "$tag" "$dmg" "$dmg.sha256" --repo "$RELEASES_REPO" "${flags[@]}"
  echo "Next: once the DMG link works, merge the feed change in orivdev/oriv.dev so oriv.dev publishes it."
  [[ -z "$NEXT_STEPS" ]] || echo "      $NEXT_STEPS"
else
  echo "Next: tag $tag, push it and create the release on $RELEASES_REPO by hand (or use --publish next time)."
fi
