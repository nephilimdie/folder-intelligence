import SwiftUI

/// A file's name in the trees: click to see it in the preview pane; the one shown is highlighted.
struct FileNameButton: View {
    @ObservedObject var store: OrganizeStore
    let url: URL
    let name: String

    var body: some View {
        Button { store.previewed = store.previewed == url ? nil : url } label: {
            Text(name)
                .font(.system(size: 12.5, weight: chosen ? .semibold : .regular))
                .foregroundStyle(Palette.ink)
                .lineLimit(1)
                .truncationMode(.middle)
                .padding(.horizontal, 4)
                .padding(.vertical, 1)
                .background(chosen ? Palette.lifted : .clear, in: RoundedRectangle(cornerRadius: 4, style: .continuous))
                .overlay {
                    if chosen { RoundedRectangle(cornerRadius: 4, style: .continuous).strokeBorder(Palette.liftedEdge) }
                }
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .help(String(localized: "Preview"))
    }

    private var chosen: Bool { store.previewed == url }
}
