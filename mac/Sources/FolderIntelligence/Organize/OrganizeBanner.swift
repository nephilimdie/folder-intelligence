import SwiftUI

/// The outcome of the last change (moved, put back), with Undo, above the tidy-up pages.
struct OrganizeBanner: View {
    @ObservedObject var store: OrganizeStore

    var body: some View {
        if let message = store.message {
            HStack(spacing: 10) {
                Image(systemName: "checkmark.circle.fill").foregroundStyle(Color.accentColor)
                Text(message).font(.system(size: 13)).foregroundStyle(Palette.ink)
                if let id = store.lastOperation {
                    Button(String(localized: "Undo")) { store.undo(id) }
                }
                Spacer()
                Button { store.message = nil } label: { Image(systemName: "xmark") }
                    .buttonStyle(.plain)
                    .foregroundStyle(Palette.muted)
                    .accessibilityLabel(Text(String(localized: "Close")))
            }
            .padding(.horizontal, 28)
            .padding(.vertical, 10)
            .background(Palette.lifted)
        }
    }
}
