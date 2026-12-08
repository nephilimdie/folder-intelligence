import SwiftUI

/// A contact changed by a merge, a fix, a photo or an import, in History: as it was → as it became.
struct ContactChangeRow: View {
    let before: String
    let after: String
    var changes: [ContactFieldChange] = []
    let undone: Bool

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            names
            ForEach(changes, id: \.self) { change in
                Text(change.text)
                    .font(.system(size: 12)).foregroundStyle(Palette.muted)
                    .padding(.leading, 24)
                    .lineLimit(2)
            }
        }
        .strikethrough(undone)
        .padding(.vertical, 3)
        .accessibilityElement(children: .combine)
    }

    private var names: some View {
        HStack(spacing: 8) {
            Image(systemName: "person.crop.circle").foregroundStyle(Palette.muted)
            Text(before.isEmpty ? after : before).foregroundStyle(Palette.ink)
            if !after.isEmpty && !before.isEmpty && after != before {
                Image(systemName: "arrow.right").font(.system(size: 10)).foregroundStyle(Palette.muted)
                Text(after).foregroundStyle(Palette.ink)
            }
        }
        .font(.system(size: 13))
    }
}
