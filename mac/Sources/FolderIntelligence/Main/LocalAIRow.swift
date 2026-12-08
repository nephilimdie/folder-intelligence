import SwiftUI

/// At the foot of the sidebar, only when the local model is off: what that means for your searches
/// and, when it is Ollama, a button that starts it. Nothing is shown while the model is ready.
struct LocalAIRow: View {
    @ObservedObject var ai: LocalAI

    var body: some View {
        if let status = ai.status, status.isOff {
            VStack(alignment: .leading, spacing: 6) {
                Label {
                    Text(String(localized: "The local AI is off"))
                        .font(.system(size: 12, weight: .semibold))
                        .foregroundStyle(Palette.ink)
                } icon: {
                    Image(systemName: "bolt.slash.fill").foregroundStyle(.orange)
                }
                Text(String(localized: "Searches find only the words you type, without understanding the question."))
                    .font(.system(size: 11.5))
                    .foregroundStyle(Palette.muted)
                    .lineLimit(3)
                if ai.canStart {
                    Button {
                        ai.startOllama()
                    } label: {
                        if ai.starting {
                            HStack(spacing: 6) {
                                ProgressView().controlSize(.mini)
                                Text(String(localized: "Starting Ollama…"))
                            }
                        } else {
                            Text(String(localized: "Start Ollama"))
                        }
                    }
                    .controlSize(.small)
                    .disabled(ai.starting)
                } else if let reason = status.reason, !reason.isEmpty {
                    Text(reason)
                        .font(.system(size: 11.5))
                        .foregroundStyle(Palette.muted)
                        .textSelection(.enabled)
                        .lineLimit(3)
                }
            }
            .padding(10)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(Palette.ink.opacity(0.05), in: RoundedRectangle(cornerRadius: 8, style: .continuous))
            .accessibilityElement(children: .contain)
            .transition(.opacity)
        }
    }
}
