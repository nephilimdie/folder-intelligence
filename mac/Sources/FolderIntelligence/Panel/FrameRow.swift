import SwiftUI

/// One frame: its number on the film edge, a print of the file, name, folder, and the facts that
/// help choosing. The chosen frame is circled in grease pencil.
struct FrameRow: View {
    let hit: FileHit
    let number: Int
    let showsHint: Bool
    let selected: Bool
    let select: () -> Void
    let open: () -> Void
    let preview: () -> Void

    @State private var hovering = false
    @State private var drawn: CGFloat = 0
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        HStack(spacing: 12) {
            Text(String(format: "%02dA", number))
                .font(.system(size: 11, weight: .semibold, design: .monospaced))
                .foregroundStyle(selected ? Palette.grease : Palette.frameNumber)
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
        .background(hovering && !selected ? Palette.hover : .clear,
                    in: RoundedRectangle(cornerRadius: 10, style: .continuous))
        .overlay {
            if selected {
                GreasePencilLoop(seed: number)
                    .trim(from: 0, to: drawn)
                    .stroke(Palette.grease, style: StrokeStyle(lineWidth: 2.4, lineCap: .round, lineJoin: .round))
                    .padding(.leading, -11)
                    .padding(.trailing, -10)
                    .padding(.vertical, 1)
                    .allowsHitTesting(false)
            }
        }
        .contentShape(Rectangle())
        .onHover { hovering = $0 }
        .onTapGesture(count: 2, perform: open)
        .onTapGesture(perform: select)
        .onChange(of: selected, initial: true) { _, isSelected in
            guard isSelected else { return }
            drawn = reduceMotion ? 1 : 0
            withAnimation(.easeOut(duration: 0.32)) { drawn = 1 }
        }
        .onDrag { NSItemProvider(contentsOf: hit.url) ?? NSItemProvider() }
        .contextMenu { FileMenu(hit: hit, open: open, preview: preview) }
        .help(hit.path)
        .accessibilityElement(children: .combine)
        .accessibilityAddTraits(selected ? .isSelected : [])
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
