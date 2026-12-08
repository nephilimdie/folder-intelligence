import SwiftUI

/// The state of a past change, readable at a glance: a symbol in its colour and the word, capitalised
/// like every other label ("Done", "Undone", "Partly failed").
struct HistoryStatus: View {
    let status: String
    let label: String

    var body: some View {
        Label {
            Text(label.prefix(1).uppercased() + label.dropFirst())
        } icon: {
            Image(systemName: symbol).foregroundStyle(tint)
        }
        .font(.system(size: 11))
        .foregroundStyle(.secondary)
        .labelStyle(.titleAndIcon)
    }

    private var symbol: String {
        switch status {
        case "done": "checkmark.circle.fill"
        case "undone", "partially_undone": "arrow.uturn.backward.circle"
        default: "exclamationmark.triangle.fill"
        }
    }

    private var tint: Color {
        switch status {
        case "done": .green
        case "undone", "partially_undone": .secondary
        default: .orange
        }
    }
}
