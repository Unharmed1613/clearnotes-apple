import WebKit
import Security
import ClearnotesCore

final class ProbeHost: NSObject, WKScriptMessageHandlerWithReply, WKNavigationDelegate {
    private let handler = AssetSchemeHandler()
    private let keychain = Keychain(service: "eu.clearnotes.probe")
    private let dir: URL = {
        let d = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask)[0].appendingPathComponent("clearnotes-probe")
        try? FileManager.default.createDirectory(at: d, withIntermediateDirectories: true)
        return d
    }()

    func makeWebView() -> WKWebView {
        #if os(macOS)
        // CI must never hang on a keychain dialog; a denied read becomes error -25308 in the report.
        if ProcessInfo.processInfo.environment["PROBE_NONINTERACTIVE"] == "1" { SecKeychainSetUserInteractionAllowed(false) }
        #endif
        let config = WKWebViewConfiguration()
        config.setURLSchemeHandler(handler, forURLScheme: appScheme)
        config.userContentController.addScriptMessageHandler(self, contentWorld: .page, name: "probe")
        let web = WKWebView(frame: .zero, configuration: config)
        web.navigationDelegate = self
        web.load(URLRequest(url: URL(string: "\(appScheme)://\(appHost)/index.html")!))
        return web
    }

    func webView(_ webView: WKWebView, decidePolicyFor action: WKNavigationAction, decisionHandler: @escaping (WKNavigationActionPolicy) -> Void) {
        decisionHandler(action.request.url.flatMap(assetPath) == nil ? .cancel : .allow)
    }

    func userContentController(_ c: WKUserContentController, didReceive m: WKScriptMessage, replyHandler: @escaping (Any?, String?) -> Void) {
        guard m.frameInfo.isMainFrame, m.frameInfo.securityOrigin.protocol == appScheme, m.frameInfo.securityOrigin.host == appHost,
              let body = m.body as? [String: Any] else { replyHandler(nil, "refused"); return }
        replyHandler(finish(body), nil)
    }

    private func marker(_ value: Any?) -> MarkerState {
        guard let s = value as? String else { return .missing }
        return s.hasPrefix("error:") ? .failed(s) : .present(s)
    }
    private func text(_ s: MarkerState) -> String {
        switch s { case .present(let v): return v; case .missing: return "missing"; case .failed(let e): return "error \(e)" }
    }

    private func finish(_ body: [String: Any]) -> [String: Any] {
        let witness = dir.appendingPathComponent("marker.txt"), reportFile = dir.appendingPathComponent("report.json")
        let old = (try? Data(contentsOf: reportFile)).flatMap { try? JSONSerialization.jsonObject(with: $0) as? [String: Any] } ?? [:]
        var markers: [String: MarkerState] = [
            "file": (try? String(contentsOf: witness, encoding: .utf8)).map { .present($0) } ?? .missing,
            "keychain": keychain.read(), "idb": marker(body["idb"]), "localStorage": marker(body["localStorage"])
        ]
        var result = judge(markers)
        let id = result.id ?? UUID().uuidString
        if result.id == nil {
            try? id.write(to: witness, atomically: true, encoding: .utf8)
            // A keychain that cannot be read is already in result.lost; only add to an empty one.
            let status = markers["keychain"] == .missing ? keychain.add(id) : errSecSuccess
            if status != errSecSuccess { markers["keychain"] = .failed("\(status)"); result = (.lost, id, ["keychain"]) }
        }
        let info = Bundle.main.infoDictionary ?? [:]
        let version = info["CFBundleShortVersionString"] as? String ?? "?"
        var history = old["history"] as? [String] ?? []
        history.append("\(ISO8601DateFormatter().string(from: Date())) v\(version) \(result.verdict.rawValue) \(result.lost.joined(separator: ","))")
        let report: [String: Any] = [
            "version": version, "build": info["CFBundleVersion"] as? String ?? "?",
            "system": ProcessInfo.processInfo.operatingSystemVersionString,
            "starts": (old["starts"] as? Int ?? 0) + 1, "verdict": result.verdict.rawValue, "id": id,
            "lost": result.lost, "history": Array(history.suffix(40)),
            "markers": markers.mapValues(text), "checks": body["checks"] as? [String: Bool] ?? [:]
        ]
        if let data = try? JSONSerialization.data(withJSONObject: report, options: [.prettyPrinted, .sortedKeys]) { try? data.write(to: reportFile, options: .atomic) }
        return report
    }
}
