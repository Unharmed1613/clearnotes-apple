import XCTest
@testable import ClearnotesCore

final class AssetPathTests: XCTestCase {
    private func path(_ s: String) -> String? { URL(string: s).flatMap(assetPath) }
    func testAllowed() {
        XCTAssertEqual(path("clearnotes://app/index.html"), "index.html")
        XCTAssertEqual(path("clearnotes://app/fonts/Inter.ttf?v=1"), "fonts/Inter.ttf")
    }
    func testRejected() {
        for s in ["clearnotes://other/index.html", "https://app/index.html", "clearnotes://app/", "clearnotes://app/../x",
                  "clearnotes://app/%2e%2e/x", "clearnotes://app/a%5Cb", "clearnotes://user@app/index.html",
                  "clearnotes://app:80/index.html", "clearnotes://app//etc/passwd"] {
            XCTAssertNil(path(s), s)
        }
    }
    func testMime() {
        XCTAssertEqual(mimeType("a.mjs"), "text/javascript")
        XCTAssertEqual(mimeType("a.ttf"), "font/ttf")
        XCTAssertEqual(mimeType("a.bin"), "application/octet-stream")
    }
}
