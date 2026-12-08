import SwiftUI

/// One contact on a line: its name, then the numbers and emails that tell it apart.
struct BookCardLine: View {
    let card: BookCard
    var emphasized = false

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 10) {
            Text(card.shownName)
                .font(.system(size: 13, weight: emphasized ? .semibold : .regular))
                .foregroundStyle(card.name.isEmpty ? Palette.muted : Palette.ink)
                .lineLimit(1)
            Text(card.details)
                .font(.system(size: 12))
                .foregroundStyle(Palette.muted)
                .lineLimit(1)
                .truncationMode(.middle)
            Spacer(minLength: 0)
            if card.hasImage {
                Image(systemName: "photo").font(.system(size: 11)).foregroundStyle(Palette.faint)
                    .help(String(localized: "Has a photo"))
            }
        }
        .accessibilityElement(children: .combine)
    }
}
