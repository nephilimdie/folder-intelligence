import SwiftUI

/// Right-click menu of a frame: the Finder's own verbs.
struct FileMenu: View {
    let hit: FileHit
    let open: () -> Void
    let preview: () -> Void
    /// Search with this photo (images only): where else it is, its copies and crops.
    var findPhoto: ((FileHit) -> Void)?

    var body: some View {
        Button(String(localized: "Open")) { open() }
        Button(String(localized: "Quick Look")) { preview() }
        if hit.isImage, let findPhoto {
            Button(String(localized: "Search with This Photo")) { findPhoto(hit) }
        }
        Button(String(localized: "Show in Finder")) { FileActions.reveal(hit) }
        Button(String(localized: "Copy Path")) { FileActions.copyPath(hit) }
        ShareLink(item: hit.url) { Text(String(localized: "Share…")) }
    }
}
