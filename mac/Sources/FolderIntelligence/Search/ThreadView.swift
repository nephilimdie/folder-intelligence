import SwiftUI

/// A search as a short conversation: the first question is the title and its answer the opening
/// prose; each refinement you asked follows ("› only the 2022 ones") with the AI's reply; then the
/// files of the latest answer that found some.
struct ThreadView: View {
    let thread: SearchThread
    @ObservedObject var store: SearchStore
    @Binding var chosen: FileHit?
    let preview: ([FileHit], Int) -> Void
    let findPhoto: (FileHit) -> Void

    private let tint = AppSection.search.tint

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            Text(thread.title)
                .font(.system(size: 34, weight: .bold))
                .foregroundStyle(Palette.ink)
                .textSelection(.enabled)
                .fixedSize(horizontal: false, vertical: true)
            ForEach(Array(thread.turns.enumerated()), id: \.element.id) { index, turn in
                VStack(alignment: .leading, spacing: 18) {
                    if index > 0 {
                        Label(turn.question, systemImage: "arrow.turn.down.right")
                            .font(.system(size: 15, weight: .semibold))
                            .foregroundStyle(Palette.ink)
                            .padding(.horizontal, 12)
                            .padding(.vertical, 7)
                            .background(tint.opacity(0.10), in: Capsule())
                    }
                    answer(turn)
                }
                .id(turn.id)   // a new refinement scrolls here: its question and answer, the files below
            }
            if !thread.pending.isEmpty {
                Text(String(localized: "Then: \(thread.pending.joined(separator: " · "))"))
                    .font(.system(size: 12.5))
                    .foregroundStyle(Palette.muted)
            }
            if !thread.hits.isEmpty {
                ResultsSection(hits: thread.hits, table: thread.table, chosen: $chosen, preview: preview,
                               findPhoto: findPhoto, excludeFolder: { hit in
                                   let folder = hit.url.deletingLastPathComponent().lastPathComponent
                                   store.ask(String(localized: "exclude \(folder)"), refine: true)
                               })
            }
        }
        .frame(maxWidth: 860, alignment: .leading)
        .padding(.horizontal, 36)
        .padding(.top, 28)
        .frame(maxWidth: .infinity)
    }

    @ViewBuilder private func answer(_ turn: Turn) -> some View {
        if let text = turn.text, !text.isEmpty {
            if turn.error != nil {
                Label(text, systemImage: "exclamationmark.triangle").font(.system(size: 15)).foregroundStyle(Palette.ink)
            } else {
                AnswerProse(text: turn.id == thread.turns.first?.id ? summary(turn, text) : Self.plain(text), tint: tint)
            }
        }
        if turn.done && turn.withoutAI {
            Label(String(localized: "Without the local AI: I searched the words as you wrote them."),
                  systemImage: "bolt.slash")
                .font(.system(size: 12.5))
                .foregroundStyle(Palette.muted)
        }
        if !turn.done {
            HStack(spacing: 12) {
                WorkProgress(progress: turn.progress).frame(maxWidth: 520)
                Button(String(localized: "Stop")) { store.cancel(turn.jobId) }.controlSize(.small)
            }
            SlowAnswerNote(startedAt: turn.startedAt)
        }
        if turn.id == thread.last?.id, let question = turn.confirmation {
            ConfirmBar(question: question, answer: store.answer)
        }
    }

    /// The engine's reply to a refinement, without the chat's emoji at the start.
    static func plain(_ text: String) -> String {
        String(text.drop { !$0.isLetter && !$0.isNumber && $0 != "«" && $0 != "\"" })
    }

    /// A list of files found says more than "N files": where most of them are and the newest one.
    private func summary(_ turn: Turn, _ text: String) -> String {
        let hits = turn.hits
        guard turn.job?.results != nil, text.count < 80, !hits.isEmpty else { return text }
        let total = turn.job?.results?.total ?? hits.count
        let places = Dictionary(grouping: hits, by: \.shortFolder).max { $0.value.count < $1.value.count }
        var lines = [String(localized: "\(total) files for “\(turn.question)”.")]
        if let place = places, place.value.count > 1 {
            lines.append(String(localized: "\(place.value.count) of them are in \(place.key)."))
        }
        if let newest = hits.compactMap(\.when).max() {
            lines.append(String(localized: "The newest is from \(newest.formatted(date: .long, time: .omitted))."))
        }
        return lines.joined(separator: " ")
    }
}
