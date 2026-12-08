import SwiftUI

/// The same person saved more than once: the contacts as they are, and the one they become.
struct DuplicateGroupCard: View {
    let group: DuplicateGroupItem
    let busy: Bool
    let merge: () -> Void
    let ignore: () -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text(group.why.uppercased())
                .font(.system(size: 10.5, weight: .semibold)).tracking(0.4)
                .foregroundStyle(Palette.muted)
            ForEach(group.cards) { BookCardLine(card: $0) }
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                Image(systemName: "arrow.turn.down.right").font(.system(size: 11)).foregroundStyle(.tint)
                BookCardLine(card: group.merged, emphasized: true)
            }
            .padding(.top, 2)
            HStack(spacing: 10) {
                Button(String(localized: "Merge"), action: merge)
                    .buttonStyle(.borderedProminent)
                Button(String(localized: "Not the same person"), action: ignore)
                    .buttonStyle(.borderless)
                Spacer()
            }
            .controlSize(.small)
            .disabled(busy)
            .padding(.top, 2)
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Palette.card, in: RoundedRectangle(cornerRadius: 10, style: .continuous))
        .overlay { RoundedRectangle(cornerRadius: 10, style: .continuous).strokeBorder(Palette.cardEdge) }
    }
}
