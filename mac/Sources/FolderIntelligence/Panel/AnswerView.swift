import SwiftUI

/// What the engine says: the answer, exact progress while it works, yes/no buttons when an action
/// waits for you, messages from background work, and engine problems with the way out.
struct AnswerView: View {
    @ObservedObject var store: SearchStore

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            if !(store.isReady || store.status == .starting) {
                engineProblem
            }
            if store.showsTurn, let turn = store.turn {
                if let text = turn.text, !text.isEmpty {
                    answer(text, isError: turn.error != nil)
                }
                if !turn.done {
                    WorkProgress(progress: turn.progress)
                }
                if let question = store.confirmation {
                    confirm(question)
                }
            }
            if let notice = store.notice {
                Label(notice, systemImage: "info.circle")
                    .font(.system(size: 12.5))
                    .foregroundStyle(Palette.muted)
            }
        }
        .frame(maxWidth: .infinity, alignment: .leading)
        .padding(.horizontal, 20)
        .padding(.top, 14)
        .padding(.bottom, 10)
    }

    @ViewBuilder
    private func answer(_ text: String, isError: Bool) -> some View {
        let message = isError ? Text(Image(systemName: "exclamationmark.triangle")) + Text("  ") + Text(text)
                              : Text(Self.attributed(text))
        let body = message
            .font(.system(size: 14))
            .lineSpacing(2)
            .foregroundStyle(Palette.ink)
            .textSelection(.enabled)
            .frame(maxWidth: .infinity, alignment: .leading)
        if text.split(separator: "\n").count > 7 || text.count > 600 {
            ScrollView { body }.frame(height: 150)
        } else {
            body
        }
    }

    private func confirm(_ question: EngineJob.Confirmation) -> some View {
        let destructive = question.destructive == true
        return HStack(spacing: 10) {
            Text(question.question ?? String(localized: "Go ahead?"))
                .font(.system(size: 14, weight: .semibold))
                .foregroundStyle(Palette.ink)
            Spacer()
            // the prominent button is what ↵ does: No when files would change
            if destructive {
                Button(role: .destructive) { store.answer(true) } label: {
                    Text(question.yesLabel ?? String(localized: "Yes"))
                }
                .buttonStyle(.bordered)
                Button(question.noLabel ?? String(localized: "No")) { store.answer(false) }
                    .buttonStyle(.borderedProminent)
                    .tint(Palette.ink)
            } else {
                Button(question.noLabel ?? String(localized: "No")) { store.answer(false) }
                    .buttonStyle(.bordered)
                Button(question.yesLabel ?? String(localized: "Yes")) { store.answer(true) }
                    .buttonStyle(.borderedProminent)
                    .tint(Palette.ink)
            }
        }
        .controlSize(.large)
    }

    private var engineProblem: some View {
        HStack(spacing: 10) {
            Image(systemName: store.status == .waiting || store.status == .paused ? "pause.circle" : "exclamationmark.triangle")
                .foregroundStyle(Palette.muted)
            Text(store.statusText)
                .font(.system(size: 13.5))
                .foregroundStyle(Palette.ink)
            Spacer()
            if case .failed = store.status {
                Button(String(localized: "Restart engine")) { store.restartEngine() }
                SettingsLink { Text(String(localized: "Settings…")) }
            }
        }
    }

    private static func attributed(_ text: String) -> AttributedString {
        let options = AttributedString.MarkdownParsingOptions(interpretedSyntax: .inlineOnlyPreservingWhitespace)
        return (try? AttributedString(markdown: text, options: options)) ?? AttributedString(text)
    }
}
