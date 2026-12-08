import SwiftUI

/// A contact changed by a merge, a fix, a photo or an import, in History: as it was → as it became.
struct ContactChangeRow: View {
    let before: String
    let after: String
    let undone: Bool

    var body: some View {
        HStack(spacing: 8) {
            Image(systemName: "person.crop.circle").foregroundStyle(Palette.muted)
            Text(before).foregroundStyle(Palette.ink)
            if !after.isEmpty && after != before {
                Image(systemName: "arrow.right").font(.system(size: 10)).foregroundStyle(Palette.muted)
                Text(after).foregroundStyle(Palette.ink)
            } else if after.isEmpty {
                Text(String(localized: "deleted")).foregroundStyle(Palette.muted)
            }
        }
        .font(.system(size: 13))
        .strikethrough(undone)
        .padding(.vertical, 3)
        .accessibilityElement(children: .combine)
    }
}
