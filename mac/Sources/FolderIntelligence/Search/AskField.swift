import SwiftUI

/// The field where you ask: large and centred on an empty page, floating at the bottom of an answer.
struct AskField: View {
    @Binding var text: String
    var prompt: String
    var large = false
    /// Changes when the app asks for the cursor here (⌘F).
    var focusRequest = 0
    let submit: () -> Void
    @FocusState private var focused: Bool

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: "magnifyingglass").foregroundStyle(Palette.muted)
            TextField(prompt, text: $text)
                .textFieldStyle(.plain)
                .font(.system(size: large ? 18 : 14.5))
                .focused($focused)
                .onSubmit(submit)
            Button(action: submit) {
                Image(systemName: "arrow.up")
                    .font(.system(size: 13, weight: .bold))
                    .foregroundStyle(.white)
                    .frame(width: 28, height: 28)
                    .background(Color.accentColor, in: Circle())
            }
            .buttonStyle(.plain)
            .disabled(text.trimmingCharacters(in: .whitespaces).isEmpty)
            .opacity(text.trimmingCharacters(in: .whitespaces).isEmpty ? 0.4 : 1)
            .help(String(localized: "Ask (↵)"))
            .accessibilityLabel(Text(String(localized: "Ask")))
        }
        .padding(.leading, 16)
        .padding(.trailing, 8)
        .frame(height: large ? 54 : 46)
        .background(Palette.card, in: Capsule())
        .overlay { Capsule().strokeBorder(focused ? Color.accentColor.opacity(0.6) : Palette.cardEdge) }
        .shadow(color: .black.opacity(0.08), radius: 12, x: 0, y: 4)
        .onAppear { if large { focused = true } }
        .onChange(of: focusRequest) { focused = true }
    }
}
