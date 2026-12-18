#!/usr/bin/env bash
# Reproduce the QuizLint demo and record every command and its real output.
set -euo pipefail

cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python3}"
LOG="demo/demo-transcript.txt"
mkdir -p demo
: > "$LOG"

section() {
  printf '\n================================================================================\n' | tee -a "$LOG"
  printf '== %s\n' "$*" | tee -a "$LOG"
  printf '================================================================================\n' | tee -a "$LOG"
}

run() {
  printf '\n$' | tee -a "$LOG"
  printf ' %q' "$@" | tee -a "$LOG"
  printf '\n' | tee -a "$LOG"
  set +e
  "$@" 2>&1 | tee -a "$LOG"
  local code=${PIPESTATUS[0]}
  set -e
  printf '[exit %d]\n' "$code" | tee -a "$LOG"
  return 0
}

section "Environment"
run date -u
run "$PYTHON" --version
run "$PYTHON" -m quizlint --version

section "0/7 Installed console script (optional .venv)"
if [ -x .venv/bin/quizlint ]; then
  run .venv/bin/python -m pip show quizlint
  run .venv/bin/quizlint --version
  run .venv/bin/quizlint lint examples/clean_bank.json --quiet
else
  printf 'No .venv/quizlint found; skipping editable-install check (python -m quizlint still works).\n' | tee -a "$LOG"
fi

section "1/7 Test suite (stdlib unittest, offline)"
run "$PYTHON" -m unittest discover -s tests

section "2/7 Rule catalogue"
run "$PYTHON" -m quizlint rules

section "3/7 Clean bank: 100 / A, zero findings"
run "$PYTHON" -m quizlint lint examples/clean_bank.json --color never

section "4/7 Defective bank: findings, evidence, score and quality gate"
run "$PYTHON" -m quizlint lint examples/defective_bank.json --color never --fail-on none

section "5/7 Reports: JSON and static HTML (offline, single file)"
run "$PYTHON" -m quizlint lint examples/defective_bank.json --format json -o demo/defective-report.json --fail-on none
run "$PYTHON" -m quizlint lint examples/defective_bank.json --format html -o demo/defective-report.html --fail-on none
run "$PYTHON" -m quizlint lint examples/defective_bank.fixed.json --format html -o demo/fixed-report.html --fail-on none
run "$PYTHON" -m quizlint lint examples/clean_bank.json --format html -o demo/clean-report.html --fail-on none

section "6/7 Fixed bank: 100 / A, zero findings"
run "$PYTHON" -m quizlint lint examples/defective_bank.fixed.json --color never

section "7/7 YAML input and CI gate"
run "$PYTHON" -m quizlint lint examples/illustrative_bank.yaml --color never
printf '\n$ %s -m quizlint lint examples/defective_bank.json  (quality gate, no --fail-on none)\n' "$PYTHON" | tee -a "$LOG"
set +e
"$PYTHON" -m quizlint lint examples/defective_bank.json >/dev/null 2>&1
gate_code=$?
set -e
printf '[exit %d]  # expected: 1 because errors are present\n' "$gate_code" | tee -a "$LOG"

printf '\nDemo artifacts:\n' | tee -a "$LOG"
printf '  %s\n' demo/demo-transcript.txt demo/defective-report.json demo/defective-report.html demo/fixed-report.html demo/clean-report.html | tee -a "$LOG"
printf 'Transcript complete: %s\n' "$LOG" | tee -a "$LOG"
