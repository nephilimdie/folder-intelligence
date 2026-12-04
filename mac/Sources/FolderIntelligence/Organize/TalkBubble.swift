import SwiftUI

/// One message of a conversation: yours on the right, the AI's on the left.
struct TalkBubble: View {
    let text: String
    let fromUser: Bool

    var body: some View {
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
