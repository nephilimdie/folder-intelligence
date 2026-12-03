import AppKit
import QuickLookThumbnailing

/// Thumbnails from Quick Look, cached for the session.
actor ThumbnailLoader {
    struct Thumbnail {
        let image: NSImage
        let isPrint: Bool   // a real picture of the content, not just the file's icon
    }

    static let shared = ThumbnailLoader()
    private static let size = CGSize(width: 80, height: 96)

    private var cache: [URL: Thumbnail] = [:]

    func thumbnail(for url: URL) async -> Thumbnail {
        if let cached = cache[url] { return cached }
        let request = QLThumbnailGenerator.Request(fileAt: url, size: Self.size, scale: 2,
                                                   representationTypes: .thumbnail)
        let result: Thumbnail
        if let representation = try? await QLThumbnailGenerator.shared.generateBestRepresentation(for: request) {
            result = Thumbnail(image: representation.nsImage, isPrint: true)
        } else {
            result = Thumbnail(image: NSWorkspace.shared.icon(forFile: url.path), isPrint: false)
        }
        if cache.count > 400 { cache.removeAll() }
        cache[url] = result
        return result
    }
}
