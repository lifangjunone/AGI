#!/usr/bin/env bash
# End-to-end demo for MCP Sentinel. Runs fully offline against bundled fixtures.
set -uo pipefail

cd "$(dirname "$0")/.."
ROOT="$(pwd)"
if [[ -x "$ROOT/.venv/bin/mcp-sentinel" ]]; then
  CLI_CMD=("$ROOT/.venv/bin/mcp-sentinel")
elif command -v mcp-sentinel >/dev/null 2>&1; then
  CLI_CMD=("$(command -v mcp-sentinel)")
else
  # Fully offline fallback: run straight from the source tree, no install needed.
  export PYTHONPATH="$ROOT/src${PYTHONPATH:+:$PYTHONPATH}"
  CLI_CMD=(python3 -m mcp_sentinel)
fi

DEMO="$ROOT/demo"
rm -rf "$DEMO"
mkdir -p "$DEMO"
LOG="$DEMO/demo-transcript.txt"
: > "$LOG"

section() {
  printf '\n\n================================================================================\n%s\n================================================================================\n' "$1" | tee -a "$LOG"
}

display() {
  local rendered="$1"
  shift
  for argument in "$@"; do
    if [[ "$argument" =~ [[:space:]] ]]; then
      rendered+=" '$argument'"
    else
      rendered+=" $argument"
    fi
  done
  printf '$ %s\n' "$rendered" | tee -a "$LOG"
}

run() {
  local label="$1"
  shift
  section "$label"
  display "mcp-sentinel" "$@"
  "${CLI_CMD[@]}" "$@" 2>&1 | tee -a "$LOG"
  local code=${PIPESTATUS[0]}
  printf '[exit %s]\n' "$code" | tee -a "$LOG"
  return 0
}

section "0. Environment"
{
  printf '$ mcp-sentinel --version\n'
  "${CLI_CMD[@]}" --version
  printf '\n$ python3 --version\n'
  python3 --version
  printf '\nRepository: %s\n' "$ROOT"
} 2>&1 | tee -a "$LOG"

run "1. Clean configuration: gate passes (exit 0)" \
  scan fixtures/clean --no-color --db "$DEMO/history.db"

run "2. Risky + poisoned fixtures: graded findings, gate fails (exit 2)" \
  scan fixtures/risky fixtures/poisoned --no-color --db "$DEMO/history.db"

run "3. SARIF report for code scanning" \
  scan fixtures/risky fixtures/poisoned --format sarif --output "$DEMO/findings.sarif" --db "$DEMO/history.db"

section "3b. SARIF summary (rule ids and levels)"
python3 - "$DEMO/findings.sarif" <<'PY' 2>&1 | tee -a "$LOG"
import json, sys
from collections import Counter
doc = json.load(open(sys.argv[1], encoding="utf-8"))
results = doc["runs"][0]["results"]
print("SARIF version:", doc["version"])
print("results:", len(results))
print("levels:", dict(Counter(item["level"] for item in results)))
print("rules fired:", ", ".join(sorted({item["ruleId"] for item in results})))
print("first result:")
first = results[0]
print("  ruleId:", first["ruleId"], "| level:", first["level"], "| server:", first["properties"]["server"])
print("  message:", first["message"]["text"][:160])
print("  uri:", first["locations"][0]["physicalLocation"]["artifactLocation"]["uri"])
PY

run "4. Known vulnerability / malicious package advisories" \
  scan fixtures/known-bad --format json --output "$DEMO/known-bad.json" --db "$DEMO/history.db"

section "4b. Advisory matches"
python3 - "$DEMO/known-bad.json" <<'PY' 2>&1 | tee -a "$LOG"
import json, sys
doc = json.load(open(sys.argv[1], encoding="utf-8"))
for finding in doc["findings"]:
    if finding["rule_id"] in {"MCP014", "MCP019"}:
        print(f'{finding["severity"].upper():8} {finding["rule_id"]} {finding["server"]:15} {finding["message"][:130]}')
PY

run "5. Generate lockfile for the baseline" \
  lock fixtures/drift/baseline.json --lockfile "$DEMO/mcp-sentinel.lock.json"

run "6. Verify unchanged configuration (exit 0)" \
  verify fixtures/drift/baseline.json --lockfile "$DEMO/mcp-sentinel.lock.json" --no-color

run "7. Verify modified tool description + new tool (drift, exit 2)" \
  verify fixtures/drift/tampered.json --lockfile "$DEMO/mcp-sentinel.lock.json" --no-color

section "8. Tamper with the lockfile itself"
cp "$DEMO/mcp-sentinel.lock.json" "$DEMO/tampered.lock.json"
python3 - "$DEMO/tampered.lock.json" <<'PY' 2>&1 | tee -a "$LOG"
import json, sys
path = sys.argv[1]
doc = json.load(open(path, encoding="utf-8"))
doc["servers"]["docs"]["recordHash"] = "sha256:" + "0" * 64
json.dump(doc, open(path, "w", encoding="utf-8"), indent=2, sort_keys=True)
print("Edited servers.docs.recordHash in", path)
PY
run "8b. Verify tampered lockfile (integrity failure, exit 2)" \
  verify fixtures/drift/baseline.json --lockfile "$DEMO/tampered.lock.json" --no-color

run "9. Live stdio MCP probe (initialize + tools/list)" \
  probe fixtures/live/mcp.json --output "$DEMO/probed-manifest.json"

run "10. Scan the dynamically discovered tool inventory (exit 2)" \
  scan "$DEMO/probed-manifest.json" --no-color --db "$DEMO/history.db"

run "11. Scan with integrated live probe in one command (exit 2)" \
  scan fixtures/live --probe --no-color --db "$DEMO/history.db"

run "12. SQLite scan history" \
  history --db "$DEMO/history.db" --no-color

section "13. Result"
{
  printf 'Artifacts written to %s:\n' "$DEMO"
  ls -1 "$DEMO" | sed 's/^/  - /'
  printf '\nDemo transcript: %s\n' "$LOG"
} 2>&1 | tee -a "$LOG"
