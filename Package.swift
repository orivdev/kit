// swift-tools-version: 6.0
import PackageDescription

let package = Package(
    name: "OrivKit",
    platforms: [.macOS("26.0"), .iOS("26.0")],
    products: [
        .library(name: "OrivDesign", targets: ["OrivDesign"])
    ],
    targets: [
        .target(name: "OrivDesign"),
        .testTarget(name: "OrivDesignTests", dependencies: ["OrivDesign"])
    ]
)
