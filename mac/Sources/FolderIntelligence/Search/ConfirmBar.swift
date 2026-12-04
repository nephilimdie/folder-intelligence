import SwiftUI

/// The question an action waits on, with its two answers. When files would change, the prominent
/// button (and ↵) is No.
struct ConfirmBar: View {
    let question: EngineJob.Confirmation
    let answer: (Bool) -> Void

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: "questionmark.circle.fill").foregroundStyle(Color.accentColor)
            Text(question.question ?? String(localized: "Go ahead?"))
                .font(.system(size: 14, weight: .semibold))
                .foregroundStyle(Palette.ink)
            Spacer(minLength: 12)
            if question.destructive == true {
                Button(role: .destructive) { answer(true) } label: { Text(question.yesLabel ?? String(localized: "Yes")) }
                    .buttonStyle(.bordered)
                Button(question.noLabel ?? String(localized: "No")) { answer(false) }
                    .buttonStyle(.borderedProminent)
                    .keyboardShortcut(.defaultAction)
            } else {
                Button(question.noLabel ?? String(localized: "No")) { answer(false) }
                    .buttonStyle(.bordered)
                Button(question.yesLabel ?? String(localized: "Yes")) { answer(true) }
                    .buttonStyle(.borderedProminent)
                    .keyboardShortcut(.defaultAction)
            }
        }
        .controlSize(.large)
        .padding(14)
        .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
    }
}
