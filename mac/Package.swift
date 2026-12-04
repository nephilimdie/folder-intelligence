// swift-tools-version:5.10
// Folder Intelligence for Mac: menu bar app + floating search panel.
// The Python engine (`folder-intelligence --app`) runs as a child process; see mac/README.md.
import PackageDescription

let package = Package(
    name: "FolderIntelligence",
    platforms: [.macOS("15.0")],
    targets: [
        .executableTarget(
            name: "FolderIntelligence",
            path: "Sources/FolderIntelligence"
        ),
    ]
)
