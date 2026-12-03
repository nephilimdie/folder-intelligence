import SwiftUI

/// The keys that work right now, at the foot of the sheet.
struct HintBar: View {
    let selecting: Bool
    let hasText: Bool

    var body: some View {
        HStack(spacing: 18) {
            if selecting {
                hint("↵", String(localized: "Open"))
                hint(String(localized: "space"), String(localized: "Quick Look"))
                hint("⌘↵", String(localized: "Show in Finder"))
            } else {
                hint("↵", String(localized: "Ask"))
                hint("↓", String(localized: "Choose a file"))
            }
            hint("⌘1–9", String(localized: "Open frame"))
            Spacer()
            hint("esc", String(localized: "Close"))
        }
        .font(.system(size: 11.5))
        .foregroundStyle(Palette.muted)
        .padding(.horizontal, 20)
        .padding(.vertical, 9)
        .overlay(alignment: .top) { Rectangle().fill(Palette.hairline).frame(height: 1) }
    }

    private func hint(_ key: String, _ label: String) -> some View {
        HStack(spacing: 6) {
            Text(key)
                .font(.system(size: 10.5, weight: .semibold, design: .monospaced))
                .foregroundStyle(Palette.ink)
                .padding(.horizontal, 5)
                .padding(.vertical, 1)
                .background(Palette.keyCap, in: RoundedRectangle(cornerRadius: 4, style: .continuous))
            Text(label)
        }
    }
}
