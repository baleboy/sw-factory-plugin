import XCTest

/// Shared helpers for every scenario test. The app under test is installed on the
/// simulator by the factory's run-scorer.sh and is launched here by bundle identifier,
/// so this project never contains or compiles the product's code.
enum Harness {
    static let bundleID = "{{BUNDLE_ID}}"

    /// Launch the app with the hooks a scenario needs. The hook names come from
    /// the product's INTERFACE.md and nowhere else.
    static func launch(arguments: [String] = [],
                       environment: [String: String] = [:]) -> XCUIApplication {
        let app = XCUIApplication(bundleIdentifier: bundleID)
        app.launchArguments = arguments
        app.launchEnvironment = environment
        app.launch()
        return app
    }

    /// Close the app the way the system would, keeping stored data.
    static func close(_ app: XCUIApplication) {
        app.terminate()
    }
}

extension XCUIElement {
    /// A readable failure instead of a bare timeout.
    func expectToExist(_ what: String, timeout: TimeInterval = 5,
                       file: StaticString = #filePath, line: UInt = #line) {
        XCTAssertTrue(waitForExistence(timeout: timeout),
                      "Expected to see: \(what)", file: file, line: line)
    }
}
