import SwiftUI

/// Tell the AI what this folder is for and how you use it; it proposes folders (with why), and
/// you can ask for changes. The proposal appears below in "Now / After"; nothing moves until "Move".
struct AIConversation: View {
    @ObservedObject var store: OrganizeStore
    @State private var note = ""

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            if !store.conversation.isEmpty {
                ScrollViewReader { proxy in
                    ScrollView {
                        VStack(alignment: .leading, spacing: 8) {
                            ForEach(Array(store.conversation.enumerated()), id: \.offset) { index, message in
                                bubble(message.text, fromUser: message.fromUser).id(index)
                            }
                        }
                        .frame(maxWidth: .infinity, alignment: .leading)
                    }
                    .frame(maxHeight: 150)
                    .onChange(of: store.conversation.count) { _, count in
                        withAnimation { proxy.scrollTo(count - 1, anchor: .bottom) }
                    }
                }
            }
            if store.aiJob != nil {
                HStack(spacing: 12) {
                    WorkProgress(progress: store.aiProgress)
                    Button(String(localized: "Stop"), action: store.stopAI)
                }
            }
            HStack(spacing: 10) {
                Image(systemName: "sparkles").foregroundStyle(Palette.muted)
                TextField(store.conversation.isEmpty
                          ? String(localized: "Tell the AI what this folder holds and how you use it…")
                          : String(localized: "Ask for a change (e.g. split clients by year)…"),
                          text: $note, axis: .vertical)
                    .textFieldStyle(.plain)
                    .font(.system(size: 13.5))
                    .lineLimit(1...4)
                    .onSubmit(send)
                Button(String(localized: "Propose"), action: send)
                    .disabled(note.trimmingCharacters(in: .whitespaces).isEmpty || store.folder == nil || store.aiJob != nil)
            }
            .padding(10)
            .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 10, style: .continuous))
            .overlay { RoundedRectangle(cornerRadius: 10, style: .continuous).strokeBorder(Palette.liftedEdge) }
        }
        .padding(.horizontal, 20)
        .padding(.bottom, 12)
    }

    private func send() {
        store.askAI(note)
        note = ""
    }

    private func bubble(_ text: String, fromUser: Bool) -> some View {
        HStack {
            if fromUser { Spacer(minLength: 80) }
            Text(text)
                .font(.system(size: 13))
                .foregroundStyle(Palette.ink)
                .textSelection(.enabled)
                .padding(.horizontal, 12)
                .padding(.vertical, 8)
                .background(fromUser ? Palette.keyCap : Palette.hover,
                            in: RoundedRectangle(cornerRadius: 10, style: .continuous))
            if !fromUser { Spacer(minLength: 80) }
        }
    }
}
