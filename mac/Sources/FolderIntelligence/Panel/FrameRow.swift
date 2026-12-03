import SwiftUI

/// One file on the sheet: its number on the film edge, a print, name, folder, and the facts that
/// help choosing. The chosen one is lifted off the sheet like a print picked up from the table.
struct FrameRow: View {
    let hit: FileHit
    let number: Int
    let showsHint: Bool
    let selected: Bool
    let select: () -> Void
    let open: () -> Void
    let preview: () -> Void
    var findPhoto: ((FileHit) -> Void)?

    @State private var hovering = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        HStack(spacing: 12) {
            Text(String(format: "%02dA", number))
                .font(.system(size: 11, weight: .semibold, design: .monospaced))
                .foregroundStyle(selected ? Palette.mark : Palette.frameNumber)
                .frame(width: 32, alignment: .trailing)
            ThumbnailView(url: hit.url)
                .frame(width: 40, height: 48)
            VStack(alignment: .leading, spacing: 2) {
                Text(hit.name)
                    .font(.system(size: 14, weight: .semibold))
                    .foregroundStyle(Palette.ink)
                    .lineLimit(1)
                    .truncationMode(.middle)
                HStack(spacing: 0) {   // where it is, always; what it says, when that helps choosing
                    Text(hit.shortFolder)
                        .truncationMode(.head)
                        .layoutPriority(2)   // the folder first; the hint takes what is left
                    if showsHint, let hint = hit.hint {
                        Text("  ·  " + hint)
                            .truncationMode(.tail)
                            .layoutPriority(1)
                    }
                }
                .font(.system(size: 12))
                .foregroundStyle(Palette.muted)
                .lineLimit(1)
            }
            Spacer(minLength: 10)
            if hovering || selected {
                Button(action: preview) {
                    Image(systemName: "eye")
                        .font(.system(size: 14, weight: .medium))
                        .foregroundStyle(Palette.muted)
                        .frame(width: 28, height: 28)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .help(String(localized: "Quick Look (space)"))
                .accessibilityLabel(Text(String(localized: "Quick Look")))
            }
            facts
        }
        .padding(.leading, 14)
        .padding(.trailing, 22)
        .padding(.vertical, 6)
        .background { sheet }
        .animation(reduceMotion ? nil : .easeOut(duration: 0.14), value: selected)
        .contentShape(Rectangle())
        .onHover { hovering = $0 }
        .onTapGesture(count: 2, perform: open)
        .onTapGesture(perform: select)
        .onDrag { NSItemProvider(contentsOf: hit.url) ?? NSItemProvider() }
        .contextMenu { FileMenu(hit: hit, open: open, preview: preview, findPhoto: findPhoto) }
        .help(hit.path)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(selected ? .isSelected : [])
        .accessibilityAction(named: Text(String(localized: "Open")), open)
        .accessibilityAction(named: Text(String(localized: "Quick Look")), preview)
        .accessibilityAction(named: Text(String(localized: "Show in Finder"))) { FileActions.reveal(hit) }
    }

    /// The paper under the row: lifted for the chosen file, a light wash on hover.
    private var sheet: some View {
        RoundedRectangle(cornerRadius: 10, style: .continuous)
            .fill(selected ? Palette.lifted : (hovering ? Palette.hover : Color.clear))
            .overlay {
                RoundedRectangle(cornerRadius: 10, style: .continuous)
                    .strokeBorder(selected ? Palette.liftedEdge : Color.clear, lineWidth: 1)
            }
            .shadow(color: .black.opacity(selected ? 0.10 : 0), radius: 4, x: 0, y: 2)
    }

    /// Where it is when the second line is busy with the content hint; date and size to decide.
    private var facts: some View {
        VStack(alignment: .trailing, spacing: 2) {
            if let when = hit.when {
                Text(FrameRow.format(when))
            }
            if let size = hit.size, size > 0 {
                Text(ByteCountFormatter.string(fromByteCount: Int64(size), countStyle: .file))
            }
        }
        .font(.system(size: 11.5, design: .monospaced))
        .foregroundStyle(Palette.muted)
        .lineLimit(1)
    }

    private static func format(_ date: Date) -> String {
        if Calendar.current.isDateInToday(date) {
            return date.formatted(date: .omitted, time: .shortened)
        }
        let sameYear = Calendar.current.isDate(date, equalTo: Date(), toGranularity: .year)
        return sameYear ? date.formatted(.dateTime.day().month(.abbreviated))
                        : date.formatted(.dateTime.day().month(.abbreviated).year())
    }
}
