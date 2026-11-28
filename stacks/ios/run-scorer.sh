#!/bin/bash
# Build the product, install it on a wiped simulator, and run the scorer's UI tests against it.
# Usage (from the project root, or with FACTORY_ROOT set):
#   run-scorer.sh <run-dir> [-only-testing:ScorerUITests/ClassName ...]
# SCORER_SIMULATOR picks another simulator from factory.json's ios.simulators (default: the first).
# Writes build.log, scorer.log and result.xcresult into <run-dir>. Exit 0 = all selected tests passed.

set -u
RUN_DIR="${1:?usage: run-scorer.sh <run-dir> [extra xcodebuild args]}"; shift
ROOT="${FACTORY_ROOT:-$PWD}"
CFG="python3 $(cd "$(dirname "$0")/.." && pwd)/cfg.py"
cd "$ROOT" || exit 2
PROJECT="$ROOT/$($CFG ios.project)" || exit 2
SCHEME="$($CFG ios.scheme)"
FACTORY="$ROOT/$($CFG paths.factory factory)"
SIM_NAME="${SCORER_SIMULATOR:-$($CFG ios.simulators | head -1)}"
DERIVED="$FACTORY/.derived-app"
mkdir -p "$RUN_DIR"

# 0. Remove clones left by earlier failed runs.
rm -rf "$HOME/Library/Developer/XCTestDevices/"* 2>/dev/null

# 1. Fresh simulator state, so no stored data leaks between runs.
UDID=$(xcrun simctl list devices available | grep "$SIM_NAME (" | head -1 | sed -E 's/.*\(([0-9A-F-]{36})\).*/\1/')
[ -n "$UDID" ] || { echo "No simulator named $SIM_NAME"; exit 2; }
xcrun simctl shutdown "$UDID" 2>/dev/null
xcrun simctl erase "$UDID"
xcrun simctl boot "$UDID" || { echo "Could not boot $SIM_NAME"; exit 2; }

# 2. Build the product (Debug: the judging hooks exist only there) and install it.
xcodebuild build -project "$PROJECT" -scheme "$SCHEME" \
  -configuration Debug -destination "id=$UDID" -derivedDataPath "$DERIVED" > "$RUN_DIR/build.log" 2>&1 \
  || { echo "SCORER: product build failed (see $RUN_DIR/build.log)"; exit 2; }
APP=$(find "$DERIVED/Build/Products/Debug-iphonesimulator" -maxdepth 1 -name '*.app' | head -1)
xcrun simctl install "$UDID" "$APP" || { echo "Install failed"; exit 2; }

# 3. Generate and run the scorer project (made from the plugin's scorer-template at setup).
( cd "$FACTORY/scorer" && xcodegen generate --quiet ) || { echo "xcodegen failed"; exit 2; }
rm -rf "$RUN_DIR/result.xcresult"
xcodebuild test -project "$FACTORY/scorer/Scorer.xcodeproj" -scheme Scorer \
  -destination "id=$UDID" -derivedDataPath "$FACTORY/.derived-scorer" \
  -resultBundlePath "$RUN_DIR/result.xcresult" "$@" > "$RUN_DIR/scorer.log" 2>&1
STATUS=$?
# Test clones left behind by a run are 6-8 GB each; remove them now that nothing is running.
xcrun simctl --set "$HOME/Library/Developer/XCTestDevices" shutdown all >/dev/null 2>&1
rm -rf "$HOME/Library/Developer/XCTestDevices/"* 2>/dev/null
grep -E "Test Case .* (passed|failed)|error:|Expected to see" "$RUN_DIR/scorer.log" | sort -u | head -60
[ $STATUS -eq 0 ] && echo "SCORER PASS" || echo "SCORER FAIL (see $RUN_DIR/scorer.log)"
exit $STATUS
