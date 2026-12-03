import SwiftUI

/// A print of the file: the system's real thumbnail (photo, PDF page, document) on white paper
/// with a thin border; files without a thumbnail show their Finder icon.
struct ThumbnailView: View {
    let url: URL
    var size: CGSize = ThumbnailLoader.rowSize
    /// Faces to circle on the print (a person's photos).
    var marks: [CGRect] = []
    @State private var thumbnail: ThumbnailLoader.Thumbnail?

    var body: some View {
        Group {
            if let thumbnail, thumbnail.isPrint {
                Image(nsImage: thumbnail.image)
                    .resizable()
                    .aspectRatio(contentMode: .fit)
                    .overlay { if !marks.isEmpty { FaceMarks(rects: marks, lineWidth: 1.5) } }
                    .padding(2)
                    .background(Palette.print)
                    .shadow(color: .black.opacity(0.18), radius: 1.5, x: 0, y: 1)
            } else if let thumbnail {
                Image(nsImage: thumbnail.image).resizable().aspectRatio(contentMode: .fit)
            } else {
                Color.clear
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .task(id: url) {
            thumbnail = await ThumbnailLoader.shared.thumbnail(for: url, size: size)
        }
    }
}
