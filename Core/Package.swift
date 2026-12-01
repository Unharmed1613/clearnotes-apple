// swift-tools-version:5.9
import PackageDescription
let package = Package(
    name: "ClearnotesCore",
    platforms: [.iOS("16.4"), .macOS("13.3")],
    products: [.library(name: "ClearnotesCore", targets: ["ClearnotesCore"])],
    targets: [.target(name: "ClearnotesCore"), .testTarget(name: "ClearnotesCoreTests", dependencies: ["ClearnotesCore"])]
)
