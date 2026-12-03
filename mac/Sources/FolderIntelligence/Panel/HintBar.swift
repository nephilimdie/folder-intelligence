import SwiftUI

/// The keys that work right now, at the foot of the sheet: nothing is offered that would do nothing.
struct HintBar: View {
    enum State: Equatable {
        case empty(canRecall: Bool)
        case typing
        case files(count: Int)
        case choosing(count: Int)
        case confirming(defaultsToNo: Bool)
    }

    let state: State

    var body: some View {
        HStack(spacing: 18) {
            hints
            Spacer()
            hint("esc", String(localized: "Close"))
        }
        .font(.system(size: 11.5))
        .foregroundStyle(Palette.muted)
        .padding(.horizontal, 20)
        .padding(.vertical, 9)
        .overlay(alignment: .top) { Rectangle().fill(Palette.hairline).frame(height: 1) }
    }

    @ViewBuilder
    private var hints: some View {
        switch state {
        case .empty(let canRecall):
            if canRecall { hint("↑", String(localized: "Last question")) }
        case .typing:
            hint("↵", String(localized: "Ask"))
        case .files(let count):
            hint("↵", String(localized: "Ask"))
            hint("↓", String(localized: "Choose a file"))
            if count > 1 { hint("⌘1–\(min(count, 9))", String(localized: "Open by number")) }
        case .choosing(let count):
            hint("↵", String(localized: "Open"))
            hint(String(localized: "space"), String(localized: "Quick Look"))
            hint("⌘↵", String(localized: "Show in Finder"))
            if count > 1 { hint("⌘1–\(min(count, 9))", String(localized: "Open by number")) }
        case .confirming(let defaultsToNo):
            hint("↵", defaultsToNo ? String(localized: "No") : String(localized: "Yes"))
        }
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
