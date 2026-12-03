import SwiftUI

/// The column beside the files: the chosen file's preview with a caption, or a quiet note saying
/// how to choose one. Always present while there are files, so the sheet never changes shape.
struct LoupePane: View {
    let hit: FileHit?
    let open: (FileHit) -> Void
    var findPhoto: ((FileHit) -> Void)?

    var body: some View {
        VStack(spacing: 0) {
            if let hit {
                LoupeView(url: hit.url)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                caption(hit)
            } else {
                Text(String(localized: "Choose a file with ↓ or a click to preview it here."))
                    .font(.system(size: 12.5))
                    .foregroundStyle(Palette.muted)
                    .multilineTextAlignment(.center)
                    .padding(32)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            }
        }
        .background(Palette.paper)
        .overlay(alignment: .leading) { Rectangle().fill(Palette.hairline).frame(width: 1) }
    }

    private func caption(_ hit: FileHit) -> some View {
        HStack(spacing: 10) {
            Text(hit.name)
                .font(.system(size: 12, weight: .medium))
                .foregroundStyle(Palette.ink)
                .lineLimit(1)
                .truncationMode(.middle)
            Spacer(minLength: 8)
            if hit.isImage, let findPhoto {
                Button(String(localized: "Similar")) { findPhoto(hit) }
                    .controlSize(.small)
                    .help(String(localized: "Search with This Photo"))
            }
            Button(String(localized: "Open")) { open(hit) }
                .controlSize(.small)
        }
        .padding(.horizontal, 14)
        .padding(.vertical, 8)
        .overlay(alignment: .top) { Rectangle().fill(Palette.hairline).frame(height: 1) }
    }
}
