import SwiftUI

/// A file in the quiet list under the cards: a small preview, name, folder, and its date or amount.
struct FileListRow: View {
    let hit: FileHit
    let selected: Bool
    let select: () -> Void
    let open: () -> Void
    let preview: () -> Void
    var findPhoto: ((FileHit) -> Void)?
    @State private var hovering = false

    var body: some View {
        HStack(spacing: 12) {
            ThumbnailView(url: hit.url, size: CGSize(width: 64, height: 76))
                .frame(width: 28, height: 34)
            Text(hit.name)
                .font(.system(size: 13.5))
                .foregroundStyle(Palette.ink)
                .lineLimit(1)
                .truncationMode(.middle)
            Text(hit.shortFolder)
                .font(.system(size: 12.5))
                .foregroundStyle(Palette.muted)
                .lineLimit(1)
                .truncationMode(.head)
            Spacer(minLength: 10)
            if let fact = hit.amountText ?? hit.when.map(Self.format) {
                Text(fact).font(.system(size: 13, weight: .semibold)).monospacedDigit().foregroundStyle(Palette.ink)
            }
        }
        .padding(.horizontal, 8)
        .padding(.vertical, 5)
        .background(selected ? Palette.lifted : (hovering ? Palette.hover : .clear),
                    in: RoundedRectangle(cornerRadius: 8, style: .continuous))
        .contentShape(Rectangle())
        .onHover { hovering = $0 }
        .onTapGesture(count: 2, perform: open)
        .onTapGesture(perform: select)
        .onDrag { NSItemProvider(contentsOf: hit.url) ?? NSItemProvider() }
        .contextMenu { FileMenu(hit: hit, open: open, preview: preview, findPhoto: findPhoto) }
        .help(hit.path)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    static func format(_ date: Date) -> String {
        let sameYear = Calendar.current.isDate(date, equalTo: Date(), toGranularity: .year)
        return sameYear ? date.formatted(.dateTime.day().month(.abbreviated))
                        : date.formatted(.dateTime.day().month(.abbreviated).year())
    }
}
