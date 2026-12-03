import SwiftUI

/// Progress as the engine reports it: the bar is exactly as long as the work done, and appears only
/// when the total is known.
struct WorkProgress: View {
    let progress: EngineJob.Progress?

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(spacing: 8) {
                if progress?.fraction == nil && count == nil {
                    ProgressView().controlSize(.small)
                }
                Text(message)
                    .font(.system(size: 13))
                    .foregroundStyle(Palette.muted)
                    .lineLimit(1)
                    .truncationMode(.middle)
                Spacer()
                if let count {
                    Text(count)
                        .font(.system(size: 11.5, design: .monospaced))
                        .foregroundStyle(Palette.muted)
                }
            }
            if let fraction = progress?.fraction {
                GeometryReader { geometry in
                    ZStack(alignment: .leading) {
                        Capsule().fill(Palette.hairline)
                        Capsule().fill(Palette.ink)
                            .frame(width: geometry.size.width * min(max(fraction, 0), 1))
                    }
                }
                .frame(height: 3)
                .animation(.easeOut(duration: 0.2), value: fraction)
            }
        }
    }

    private var message: String {
        let text = progress?.message ?? ""
        return text.isEmpty ? String(localized: "Thinking…") : text
    }

    private var count: String? {
        guard let done = progress?.done, done > 0 else { return nil }
        let doneText = done.formatted()
        guard let total = progress?.total else { return doneText }
        return "\(doneText) / \(total.formatted())"
    }
}
