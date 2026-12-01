#!/bin/bash
# Apple/tools/sim_test.sh <device type name> <v1.app> <v2.app> <outdir>
# T1-T3 in the simulator: first start, restart, update. The keychain is judged on a real device only (T4).
set -euo pipefail
type="$1" v1="$2" v2="$3" out="$4"; mkdir -p "$out"
runtime=$(xcrun simctl list runtimes -j | python3 -c 'import json,sys; print([r["identifier"] for r in json.load(sys.stdin)["runtimes"] if r["isAvailable"] and r["platform"]=="iOS"][-1])')
id=$(xcrun simctl create probe "$type" "$runtime")
trap 'xcrun simctl delete "$id" || true' EXIT
xcrun simctl bootstatus "$id" -b
run() { # app, expected verdict, label, appearance
  xcrun simctl ui "$id" appearance "$4"
  xcrun simctl install "$id" "$1"
  local data; data=$(xcrun simctl get_app_container "$id" eu.clearnotes.probe data)
  local report="$data/Library/Application Support/clearnotes-probe/report.json" before=""
  [ -f "$report" ] && before=$(shasum "$report")
  xcrun simctl launch "$id" eu.clearnotes.probe
  for _ in $(seq 60); do [ -f "$report" ] && [ "$(shasum "$report")" != "$before" ] && break; sleep 1; done
  sleep 3
  xcrun simctl io "$id" screenshot "$out/$3.png"
  xcrun simctl terminate "$id" eu.clearnotes.probe
  sleep 2
  cp "$report" "$out/$3.json"
  [ "$(shasum "$report")" != "$before" ] || { echo "no new report: $3"; exit 1; }
  python3 tools/check_report.py "$out/$3.json" "$2" --ignore keychain
}
run "$v1" first 1-first light
run "$v1" kept 2-restart dark
run "$v2" kept 3-update light
