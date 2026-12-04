import SwiftUI

/// A file wherever the app lists one (moves, proposals, arrivals): its small preview, name and
/// folder. Click shows it in the preview pane, double click opens it, it drags out to the Finder.
struct PathRow: View {
    let url: URL
    var detail: String?
    var struck = false
    let selected: Bool
    let select: () -> Void
    @State private var hovering = false

    var body: some View {
        HStack(spacing: 10) {
            ThumbnailView(url: url, size: CGSize(width: 64, height: 76))
                .frame(width: 26, height: 32)
            VStack(alignment: .leading, spacing: 1) {
                Text(url.lastPathComponent)
                    .font(.system(size: 13))
                    .foregroundStyle(Palette.ink)
                    .strikethrough(struck)
                    .lineLimit(1)
                    .truncationMode(.middle)
                Text(detail ?? FolderTrail.steps(of: url.deletingLastPathComponent()).joined(separator: " › "))
                    .font(.system(size: 11.5))
                    .foregroundStyle(Palette.muted)
                    .lineLimit(1)
                    .truncationMode(.middle)
            }
            Spacer(minLength: 0)
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 4)
        .background(selected ? Palette.lifted : (hovering ? Palette.hover : .clear),
                    in: RoundedRectangle(cornerRadius: 8, style: .continuous))
        .contentShape(Rectangle())
        .onHover { hovering = $0 }
        .onTapGesture(count: 2) { NSWorkspace.shared.open(url) }
        .onTapGesture(perform: select)
        .onDrag { NSItemProvider(contentsOf: url) ?? NSItemProvider() }
        .contextMenu {
            Button(String(localized: "Open")) { NSWorkspace.shared.open(url) }
            Button(String(localized: "Show in Finder")) { NSWorkspace.shared.activateFileViewerSelecting([url]) }
        }
        .help(url.path)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(selected ? .isSelected : [])
        .accessibilityAction(named: Text(String(localized: "Open"))) { NSWorkspace.shared.open(url) }
    }
}
