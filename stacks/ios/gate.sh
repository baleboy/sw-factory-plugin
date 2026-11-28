#!/bin/bash
# The gate: deterministic checks with no model involved.
# Usage (from the project root, or with FACTORY_ROOT set): gate.sh <run-dir>
# Builds the app for the simulator and runs the unit tests (not the UI tests).
# Writes the full log to <run-dir>/gate.log and prints a short verdict.
# Exit code 0 = pass, 1 = fail.

set -u
RUN_DIR="${1:?usage: gate.sh <run-dir>}"
ROOT="${FACTORY_ROOT:-$PWD}"
CFG="python3 $(cd "$(dirname "$0")/.." && pwd)/cfg.py"
cd "$ROOT" || exit 2
PROJECT="$ROOT/$($CFG ios.project)" || exit 2
SCHEME="$($CFG ios.scheme)"
UNIT="$($CFG ios.unit_tests)"
FACTORY="$ROOT/$($CFG paths.factory factory)"
SIM="$($CFG ios.simulators | head -1)"
DEST="${GATE_DESTINATION:-platform=iOS Simulator,name=$SIM}"
LOG="$RUN_DIR/gate.log"
mkdir -p "$RUN_DIR"

xcodebuild test \
  -project "$PROJECT" \
  -scheme "$SCHEME" \
  -destination "$DEST" \
  -only-testing:"$UNIT" \
  -derivedDataPath "$FACTORY/.derived" \
  > "$LOG" 2>&1
STATUS=$?

if [ $STATUS -eq 0 ]; then
  echo "GATE PASS"
  grep -E "Test run with .* passed|Executed [0-9]+ tests" "$LOG" | tail -2
  exit 0
fi

echo "GATE FAIL (full log: $LOG)"
# Compiler errors and failed tests are what the builder needs; nothing else.
grep -E "error:|✘|failed|recorded an issue|BUILD FAILED|TEST FAILED" "$LOG" | sort -u | head -40
exit 1
