#!/bin/bash
# Apple/tools/mac_resign_test.sh <v1.app> <v2.app> <outdir>
# T5: certificate signature must survive an update; ad-hoc is run as a control and only reported.
# The certificate is made here and thrown away: nothing secret is stored in the repo or in GitHub.
set -euo pipefail
[ "${CI:-}" = "true" ] || { echo "runs only in CI"; exit 1; }
v1="$1" v2="$2" out="$3"; mkdir -p "$out"; work=$(mktemp -d)
dir="$HOME/Library/Application Support/clearnotes-probe"; app="$work/clearnotes-probe.app"
pass=$(/usr/bin/openssl rand -hex 16)
cat > "$work/c.cnf" <<'E'
[req]
distinguished_name=dn
x509_extensions=x
prompt=no
[dn]
CN=clearnotes probe test
[x]
keyUsage=critical,digitalSignature
extendedKeyUsage=critical,codeSigning
basicConstraints=critical,CA:false
E
/usr/bin/openssl req -x509 -newkey rsa:2048 -nodes -days 30 -config "$work/c.cnf" -keyout "$work/k.pem" -out "$work/c.pem"
/usr/bin/openssl pkcs12 -export -inkey "$work/k.pem" -in "$work/c.pem" -out "$work/i.p12" -passout "pass:$pass"
kc="$work/t.keychain-db"
security create-keychain -p "$pass" "$kc"; security unlock-keychain -p "$pass" "$kc"
security import "$work/i.p12" -k "$kc" -P "$pass" -T /usr/bin/codesign
security set-key-partition-list -S apple-tool:,apple: -k "$pass" "$kc" >/dev/null
sudo security add-trusted-cert -d -r trustRoot -p codeSign -k /Library/Keychains/System.keychain "$work/c.pem"
security list-keychains -d user -s "$kc" $(security list-keychains -d user | tr -d '"')

run() { # app, identity, expected, label, ignore
  rm -rf "$app"; ditto "$1" "$app"
  codesign --force --deep -s "$2" "$app"; codesign --verify --deep --strict "$app"
  codesign -d -r- "$app" 2>&1 | tee "$out/$4.requirement.txt"
  local before=""; [ -f "$dir/report.json" ] && before=$(shasum "$dir/report.json")
  PROBE_NONINTERACTIVE=1 "$app/Contents/MacOS/clearnotes-probe" & local pid=$!
  for _ in $(seq 60); do [ -f "$dir/report.json" ] && [ "$(shasum "$dir/report.json")" != "$before" ] && break; sleep 1; done
  sleep 3; screencapture -x "$out/$4.png" || true
  kill "$pid" || true; wait "$pid" || true
  [ -f "$dir/report.json" ] && [ "$(shasum "$dir/report.json")" != "$before" ] || { echo "no new report: $4"; return 1; }
  cp "$dir/report.json" "$out/$4.json"
  python3 tools/check_report.py "$out/$4.json" "$3" $5
}
reset() { # only the probe's own data on the disposable runner
  rm -rf "$dir" "$HOME/Library/WebKit/eu.clearnotes.probe" "$HOME/Library/WebKit/clearnotes-probe"
  security delete-generic-password -s eu.clearnotes.probe >/dev/null 2>&1 || true
}
reset
run "$v1" - first adhoc-1 "--ignore keychain"
run "$v2" - kept adhoc-2 "--ignore keychain" || echo "control: ad-hoc update lost more than the keychain"
grep -H '"keychain"' "$out"/adhoc-*.json
reset
cert="clearnotes probe test"
run "$v1" "$cert" first cert-1 ""
run "$v1" "$cert" kept cert-2-restart ""
# Known and accepted: the keychain prompt after an update. Every other loss still fails.
run "$v2" "$cert" kept cert-3-update "--accept-prompt"
for n in 1 2; do
  src="$v1"; [ "$n" = 2 ] && src="$v2"
  rm -rf "$work/dmg"; mkdir "$work/dmg"; ditto "$src" "$work/dmg/clearnotes probe.app"
  codesign --force --deep -s "$cert" "$work/dmg/clearnotes probe.app"
  hdiutil create -volname "clearnotes probe" -srcfolder "$work/dmg" -format UDZO "$out/clearnotes-probe-$n.dmg"
  hdiutil verify "$out/clearnotes-probe-$n.dmg"
done
(cd "$out" && shasum -a 256 *.dmg | tee SHA256SUMS.txt)
