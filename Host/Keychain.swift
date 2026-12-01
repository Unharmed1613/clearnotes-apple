import Foundation
import Security
import ClearnotesCore

struct Keychain {
    let service: String
    private var query: [String: Any] {
        [kSecClass as String: kSecClassGenericPassword, kSecAttrService as String: service, kSecAttrAccount as String: "marker"]
    }
    func read() -> MarkerState {
        var q = query
        q[kSecReturnData as String] = true
        var out: CFTypeRef?
        let status = SecItemCopyMatching(q as CFDictionary, &out)
        if status == errSecItemNotFound { return .missing }
        guard status == errSecSuccess, let d = out as? Data, let s = String(data: d, encoding: .utf8) else { return .failed("\(status)") }
        return .present(s)
    }
    /// Adds only; an existing value is never overwritten, so a loss stays visible.
    func add(_ value: String) -> OSStatus {
        var q = query
        q[kSecValueData as String] = Data(value.utf8)
        #if os(iOS)
        q[kSecAttrAccessible as String] = kSecAttrAccessibleAfterFirstUnlockThisDeviceOnly
        #endif
        return SecItemAdd(q as CFDictionary, nil)
    }
}
