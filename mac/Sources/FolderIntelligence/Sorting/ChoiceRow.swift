import SwiftUI

/// Another folder the file could go to: where, why, and a quiet "Move" that shows on hover.
struct ChoiceRow: View {
    let choice: PlaceChoice
    let move: () -> Void
    @State private var hovering = false

    var body: some View {
        Button(action: move) {
            HStack(alignment: .firstTextBaseline, spacing: 10) {
                VStack(alignment: .leading, spacing: 2) {
                    HStack(spacing: 6) {
                        FolderTrail(url: choice.url)
                        if choice.new { NewFolderTag() }
                    }
                    Text(choice.reason)
                        .font(.system(size: 12))
                        .foregroundStyle(Palette.muted)
                        .lineLimit(1)
                }
                Spacer(minLength: 8)
                Text(String(localized: "Move"))
                    .font(.system(size: 12, weight: .medium))
                    .foregroundStyle(Palette.ink)
                    .opacity(hovering ? 1 : 0)
            }
            .padding(.horizontal, 10)
            .padding(.vertical, 6)
            .background(hovering ? Palette.hover : .clear, in: RoundedRectangle(cornerRadius: 7, style: .continuous))
            .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .onHover { hovering = $0 }
        .help(String(localized: "Move to \(choice.display)"))
    }
}
