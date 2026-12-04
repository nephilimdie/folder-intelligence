import AppKit

/// Finder › Services › "Ask Folder Intelligence": a photo finds its copies, a folder opens a search
/// inside it. Declared under NSServices in Info.plist.
final class ServiceProvider: NSObject {
    var onFiles: ([URL]) -> Void = { _ in }
    var onPutAway: ([URL]) -> Void = { _ in }

    @objc func askFolderIntelligence(_ pasteboard: NSPasteboard, userData: String?,
                                     error: AutoreleasingUnsafeMutablePointer<NSString?>) {
        let options: [NSPasteboard.ReadingOptionKey: Any] = [.urlReadingFileURLsOnly: true]
        let urls = pasteboard.readObjects(forClasses: [NSURL.self], options: options) as? [URL] ?? []
        guard !urls.isEmpty else { return }
        onFiles(urls)
    }

    /// Finder › Services › "Put Away with Folder Intelligence": the files go on the tray with a proposal.
    @objc func putAwayWithFolderIntelligence(_ pasteboard: NSPasteboard, userData: String?,
                                             error: AutoreleasingUnsafeMutablePointer<NSString?>) {
        let options: [NSPasteboard.ReadingOptionKey: Any] = [.urlReadingFileURLsOnly: true]
        let urls = pasteboard.readObjects(forClasses: [NSURL.self], options: options) as? [URL] ?? []
        guard !urls.isEmpty else { return }
        onPutAway(urls)
    }
}
