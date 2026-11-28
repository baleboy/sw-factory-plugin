# iOS stack notes

Learned on the first factory project (an iOS app, SwiftUI, iOS 17+). Every role gets this file in its run prompt.

## Tools

- `xcodebuild` builds and tests; `xcodegen` generates the scorer's Xcode project from `project.yml`.
- `stacks/ios/gate.sh <run-dir>` builds and runs the unit tests (the target in `ios.unit_tests`). No model is involved.
- `stacks/ios/run-scorer.sh <run-dir> -only-testing:ScorerUITests/<Class>` wipes the simulator, builds the product in Debug, installs it and runs the scorer's UI tests. Set `SCORER_SIMULATOR` to use another simulator from `ios.simulators`.
- Simulators: use only those in `ios.simulators`. Do not create new ones (they cost gigabytes).

## Builder

- Unit test command: `xcodebuild test -project <ios.project> -scheme <ios.scheme> -destination 'platform=iOS Simulator,name=<first simulator>' -only-testing:<ios.unit_tests> -parallel-testing-enabled NO`. Keep build output in ignored folders inside the repository (`-derivedDataPath build/dd`).
- The judging hooks (start data, a settable clock, notification permission, closing the app, and so on, as `build.md` asks) exist only in Debug builds.
- The contract with the judges is `INTERFACE.md`: every launch argument and environment hook with its exact syntax, and the accessibility identifier of every control, by screen. Never rename an identifier or a hook; if you must, say so in your report and in `INTERFACE.md`.
- Check your screens on every simulator in `ios.simulators`, at the default text size and at a large accessibility text size. Text must scale without clipping; tap targets at least 44 by 44 points.

## Judges

- Drive the app with XCUITest from the scorer project in `<paths.factory>/scorer/` (`Harness.swift` launches it by bundle identifier, so the tests never compile the product's code).
- Take the starting state through the hooks in `INTERFACE.md`; time passing through the clock hook; the system closing the app through `Harness.close` and a relaunch with the same stored data.
- Screenshots: `XCTAttachment` in the test, exported with `xcrun xcresulttool`. Accessibility frames give outer boxes only; measure margins inside tags, labels and buttons in pixels on a native-scale crop.

## Known problems

- **XCTest "loses the app" on older runtimes** (seen on iPhone SE, iOS 18.1): the app crashes inside `XCTAutomationSupport` (`runtime_issue_os_log_fault_callback`) after the system throttles the app's logging. It is not a product bug. Re-run; if it keeps happening, check that device by screenshots and say so.
- A simulator's AccessibilityControlsExtension can crash when the text size is changed; harmless.
- Disk: `result.xcresult` bundles are hundreds of MB and test device clones under `~/Library/Developer/XCTestDevices` are 6-8 GB each. `run-scorer.sh` removes the clones; the orchestrator deletes old result bundles after each run. Never wipe `~/Library/Developer/CoreSimulator` without asking the user.
- `curl` to the monitor can fail inside the sandbox even when it runs; check the port with `lsof`.
