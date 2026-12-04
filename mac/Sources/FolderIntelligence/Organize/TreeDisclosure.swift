import SwiftUI

/// One folder line of a tree: the chevron opens it, the content is indented below.
struct TreeDisclosure<Label: View, Content: View>: View {
    let depth: Int
    @State var expanded: Bool
    @ViewBuilder let label: () -> Label
    @ViewBuilder let content: () -> Content

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            HStack(spacing: 6) {
                Button { withAnimation(.easeOut(duration: 0.15)) { expanded.toggle() } } label: {
                    Image(systemName: "chevron.right")
                        .font(.system(size: 10, weight: .semibold))
                        .foregroundStyle(Palette.muted)
                        .rotationEffect(.degrees(expanded ? 90 : 0))
                        .frame(width: 14, height: 18)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .accessibilityLabel(Text(expanded ? String(localized: "Close") : String(localized: "Open")))
                label()
            }
            .padding(.leading, CGFloat(depth) * TreeIndent.step)
            if expanded { content() }
        }
    }
}

enum TreeIndent {
    static let step: CGFloat = 18
    /// Files sit under their folder's name, past the chevron.
    static func file(_ depth: Int) -> CGFloat { CGFloat(depth) * step + 20 }
}
