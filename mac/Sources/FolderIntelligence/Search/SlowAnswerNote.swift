import SwiftUI

/// A question still unanswered after a while says why it may be waiting: the local model answers one
/// app at a time, so another app (or a long background job) can hold it for a few minutes.
struct SlowAnswerNote: View {
    let startedAt: Date
    private static let patience: TimeInterval = 20

    var body: some View {
        TimelineView(.periodic(from: startedAt, by: 5)) { context in
            if context.date.timeIntervalSince(startedAt) > Self.patience {
                Label(String(localized: "The local AI is slower than usual: it may be busy with another app. Your question stays in line."),
                      systemImage: "hourglass")
                    .font(.system(size: 12.5))
                    .foregroundStyle(Palette.muted)
                    .fixedSize(horizontal: false, vertical: true)
                    .transition(.opacity)
            }
        }
    }
}
