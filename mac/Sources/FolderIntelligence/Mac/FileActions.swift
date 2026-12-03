import AppKit

/// What the Finder would do with a file.
enum FileActions {
    static func open(_ hit: FileHit) {
        NSWorkspace.shared.open(hit.url)
    }

    static func reveal(_ hit: FileHit) {
        NSWorkspace.shared.activateFileViewerSelecting([hit.url])
    }

    static func copyPath(_ hit: FileHit) {
        NSPasteboard.general.clearContents()
        NSPasteboard.general.setString(hit.path, forType: .string)
    }
}
