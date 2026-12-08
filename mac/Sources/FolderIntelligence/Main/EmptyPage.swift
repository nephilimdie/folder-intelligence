import SwiftUI

/// A page with nothing on it yet, drawn the same way everywhere: what goes here, why, and the one
/// action that starts it. Pages that take dropped files light up the whole area while you drag.
struct EmptyPage: View {
    let title: String
    let symbol: String
    let message: String
    let action: String
    let perform: () -> Void
    /// A file is being dragged over the page.
    var targeted = false

    var body: some View {
        ContentUnavailableView {
            Label(title, systemImage: symbol)
        } description: {
            Text(message)
        } actions: {
            Button(action, action: perform)
                .buttonStyle(.borderedProminent)
                .controlSize(.large)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .overlay {
            if targeted {
                RoundedRectangle(cornerRadius: 14, style: .continuous)
                    .strokeBorder(.tint, style: StrokeStyle(lineWidth: 2, dash: [7, 5]))
                    .background(.tint.opacity(0.06), in: RoundedRectangle(cornerRadius: 14, style: .continuous))
                    .padding(16)
                    .transition(.opacity)
                    .allowsHitTesting(false)
            }
        }
        .animation(.easeOut(duration: 0.15), value: targeted)
    }
}
