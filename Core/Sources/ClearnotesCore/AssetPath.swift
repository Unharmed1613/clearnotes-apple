import Foundation

public let appScheme = "clearnotes", appHost = "app"

public func assetPath(_ url: URL) -> String? {
    guard url.scheme == appScheme, url.host == appHost, url.port == nil, url.user == nil,
          let decoded = URLComponents(url: url, resolvingAgainstBaseURL: false)?.path,
          decoded.hasPrefix("/"), decoded.count > 1 else { return nil }
    let path = String(decoded.dropFirst())
    let parts = path.split(separator: "/", omittingEmptySubsequences: false)
    guard !path.contains("\\"), !path.contains("\0"), parts.allSatisfy({ !$0.isEmpty && $0 != "." && $0 != ".." }) else { return nil }
    return path
}

public func mimeType(_ path: String) -> String {
    switch (path as NSString).pathExtension.lowercased() {
    case "html": return "text/html"
    case "js", "mjs": return "text/javascript"
    case "css": return "text/css"
    case "ttf": return "font/ttf"
    default: return "application/octet-stream"
    }
}
