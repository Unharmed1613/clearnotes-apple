import XCTest
@testable import ClearnotesCore

final class VerdictTests: XCTestCase {
    func testAllMissingIsFirstStart() {
        let r = judge(["file": .missing, "idb": .missing])
        XCTAssertEqual(r.verdict, .first); XCTAssertNil(r.id); XCTAssertEqual(r.lost, [])
    }
    func testAllEqualIsKept() {
        let r = judge(["file": .present("a"), "idb": .present("a")])
        XCTAssertEqual(r.verdict, .kept); XCTAssertEqual(r.id, "a")
    }
    func testOneMissingIsLost() {
        let r = judge(["file": .present("a"), "idb": .missing, "keychain": .present("a")])
        XCTAssertEqual(r.verdict, .lost); XCTAssertEqual(r.lost, ["idb"])
    }
    func testErrorCountsAsLost() {
        XCTAssertEqual(judge(["file": .present("a"), "keychain": .failed("-25308")]).lost, ["keychain"])
    }
    func testErrorOnFirstStartIsLostToo() {
        let r = judge(["file": .missing, "keychain": .failed("-34018")])
        XCTAssertEqual(r.verdict, .lost); XCTAssertEqual(r.lost, ["keychain"])
    }
    func testOtherIdIsLost() {
        let r = judge(["file": .present("a"), "idb": .present("b")])
        XCTAssertEqual(r.id, "a"); XCTAssertEqual(r.lost, ["idb"])
    }
}
