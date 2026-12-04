import SwiftUI

/// What the engine is doing on its own (reading files, faces, photos) with the exact progress, or
/// its state when it is not ready; nothing when all is quiet.
struct BackgroundStatus: View {
    @ObservedObject var store: SearchStore

    var body: some View {
        if let work = store.background {
            VStack(alignment: .leading, spacing: 5) {
                HStack {
                    Text(work.label).lineLimit(1)
                    Spacer(minLength: 6)
                    if let count = work.count { Text(count).monospacedDigit() }
                }
                .font(.system(size: 11.5))
                .foregroundStyle(Palette.muted)
                if let fraction = work.fraction {
                    ProgressView(value: min(max(fraction, 0), 1)).progressViewStyle(.linear).controlSize(.small)
                }
            }
            .accessibilityElement(children: .combine)
        } else if !store.isReady {
            Label(store.statusText, systemImage: "pause.circle")
                .font(.system(size: 11.5))
                .foregroundStyle(Palette.muted)
                .lineLimit(2)
        }
    }
}
