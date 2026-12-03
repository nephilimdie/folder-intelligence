import SwiftUI

/// The film rebate under the field: sprocket holes, the frame count and the engine's state.
/// It carries real status, never decoration alone.
struct FilmEdge: View {
    @ObservedObject var store: SearchStore

    var body: some View {
        HStack(spacing: 10) {
            sprockets
            Text(left)
            Spacer(minLength: 12)
            Text(right).lineLimit(1)
            sprockets
        }
        .font(.system(size: 10, weight: .semibold, design: .monospaced))
        .tracking(0.8)
        .textCase(.uppercase)
        .foregroundStyle(Palette.edgeText)
        .padding(.horizontal, 20)
        .padding(.vertical, 5)
        .background(Palette.edge)
    }

    private var left: String {
        if store.query.isEmpty && !store.showsTurn { return "Folder Intelligence" }
        if store.searching && !store.showsTurn { return String(localized: "Searching…") }
        return String(localized: "Folder Intelligence · \(store.hits.count) frames")
    }

    private var right: String {
        if let running = store.runningJobs.first, !store.isAnswering {
            return String(localized: "Working: \(running.title)")
        }
        switch store.idlePhase {
        case "scan", "enrich": return String(localized: "Reading watched folders")
        default: return store.statusText
        }
    }

    private var sprockets: some View {
        HStack(spacing: 6) {
            ForEach(0..<3, id: \.self) { _ in
                RoundedRectangle(cornerRadius: 1.2).fill(Palette.sprocket).frame(width: 9, height: 6)
            }
        }
        .accessibilityHidden(true)
    }
}
