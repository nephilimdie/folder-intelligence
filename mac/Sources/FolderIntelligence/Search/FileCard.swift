import SwiftUI

/// One of the best files as a card: its real preview large, the name, where it is and the fact that
/// helps choosing. Click selects (the preview opens on the right), double click opens.
struct FileCard: View {
    let hit: FileHit
    var about: String?   // a short line about the file, from the engine
    let selected: Bool
    let select: () -> Void
    let open: () -> Void
    let preview: () -> Void
    var findPhoto: ((FileHit) -> Void)?
    var excludeFolder: ((FileHit) -> Void)?

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            ThumbnailView(url: hit.url, size: CGSize(width: 360, height: 300))
                .padding(14)
                .frame(maxWidth: .infinity)
                .frame(height: 176)
                .background(Palette.well)
            VStack(alignment: .leading, spacing: 3) {
                Text(hit.title?.isEmpty == false ? hit.title! : hit.name)
                    .font(.system(size: 13.5, weight: .semibold))
                    .foregroundStyle(Palette.ink)
                    .lineLimit(2)
                    .truncationMode(.middle)
                    .frame(maxWidth: .infinity, alignment: .leading)
                if let about, !about.isEmpty {
                    Text(about)
                        .font(.system(size: 12))
                        .foregroundStyle(Palette.muted)
                        .lineLimit(3, reservesSpace: true)
                        .padding(.bottom, 2)
                }
                Spacer(minLength: 0)   // where it is and the fact sit at the bottom of every card
                HStack(spacing: 6) {
                    Text(hit.shortFolder).lineLimit(1).truncationMode(.head)
                    Spacer(minLength: 4)
                    if let fact = hit.amountText ?? hit.when.map(FileListRow.format) {
                        Text(fact).foregroundStyle(Palette.ink).fontWeight(.semibold).monospacedDigit()
                    }
                }
                .font(.system(size: 12))
                .foregroundStyle(Palette.muted)
            }
            .padding(.horizontal, 12)
            .padding(.vertical, 10)
            .frame(maxHeight: .infinity, alignment: .top)
        }
        .background(Palette.card)
        .clipShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
        .overlay {
            RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(selected ? AnyShapeStyle(.tint) : AnyShapeStyle(Palette.cardEdge), lineWidth: selected ? 2 : 1)
        }
        .shadow(color: Palette.cardShadow, radius: 6, x: 0, y: 2)
        .contentShape(Rectangle())
        .onTapGesture(count: 2, perform: open)
        .onTapGesture(perform: select)
        .onDrag { NSItemProvider(contentsOf: hit.url) ?? NSItemProvider() }
        .contextMenu {
            FileMenu(hit: hit, open: open, preview: preview, findPhoto: findPhoto)
            if let excludeFolder {
                Divider()
                Button(String(localized: "Leave Out the “\(hit.url.deletingLastPathComponent().lastPathComponent)” Folder")) {
                    excludeFolder(hit)
                }
            }
        }
        .help(hit.path)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(selected ? .isSelected : [])
        .accessibilityAction(named: Text(String(localized: "Open")), open)
        .accessibilityAction(named: Text(String(localized: "Quick Look")), preview)
    }
}
