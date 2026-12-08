import SwiftUI

/// Every contact and the three kinds of work on the Contacts page, each with its count; the
/// chosen one is lit.
struct ContactsTabBar: View {
    @Binding var tab: ContactsTab
    let scan: BookScan

    var body: some View {
        HStack(spacing: 2) {
            ForEach(ContactsTab.allCases) { item in
                let chosen = item == tab
                Button { tab = item } label: {
                    Text(item.title(item.count(in: scan)))
                        .font(.system(size: 12.5, weight: chosen ? .semibold : .regular))
                        .foregroundStyle(chosen ? Palette.ink : Palette.muted)
                        .padding(.horizontal, 14)
                        .padding(.vertical, 5)
                        .background(chosen ? Palette.lifted : .clear, in: Capsule())
                        .overlay { if chosen { Capsule().strokeBorder(Palette.liftedEdge.opacity(0.5)) } }
                        .contentShape(Capsule())
                }
                .buttonStyle(.plain)
                .accessibilityAddTraits(chosen ? .isSelected : [])
            }
        }
        .padding(3)
        .background(Palette.chip, in: Capsule())
    }
}
