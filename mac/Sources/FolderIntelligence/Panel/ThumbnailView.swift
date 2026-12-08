import SwiftUI

/// A print of the file: the system's real thumbnail (photo, PDF page, document) on white paper
/// with a thin border. Until Quick Look answers (it can take a while right after launch) and for
/// files without a thumbnail, the file's Finder icon stands in: never an empty box.
struct ThumbnailView: View {
    let url: URL
    var size: CGSize = ThumbnailLoader.rowSize
    /// Faces to circle on the print (a person's photos).
    var marks: [CGRect] = []
    @State private var thumbnail: ThumbnailLoader.Thumbnail?

    /// On a large card the icon keeps a readable size instead of filling the whole preview.
    private var iconSide: CGFloat? { size.height >= 200 ? 88 : nil }

    var body: some View {
        Group {
            if let thumbnail, thumbnail.isPrint {
                Image(nsImage: thumbnail.image)
                    .resizable()
                    .aspectRatio(contentMode: .fit)
                    .overlay { if !marks.isEmpty { FaceMarks(rects: marks, lineWidth: 1.5) } }
                    .padding(2)
                    .background(Palette.page)
                    .shadow(color: .black.opacity(0.18), radius: 1.5, x: 0, y: 1)
                    .transition(.opacity)
            } else {
                Image(nsImage: thumbnail?.image ?? NSWorkspace.shared.icon(forFile: url.path))
                    .resizable()
                    .aspectRatio(contentMode: .fit)
                    .frame(maxWidth: iconSide, maxHeight: iconSide)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .animation(.easeOut(duration: 0.2), value: thumbnail?.isPrint)
        .accessibilityHidden(true)   // the name next to it says what the file is
        .task(id: url) {
            thumbnail = await ThumbnailLoader.shared.thumbnail(for: url, size: size)
        }
    }
}
