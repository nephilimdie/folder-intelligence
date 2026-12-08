import SwiftUI

/// The title of a group on the Contacts page, what it is about, and its one action for all.
struct ContactsHeading<Action: View>: View {
    let title: String
    let note: String
    @ViewBuilder var action: () -> Action

    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            VStack(alignment: .leading, spacing: 3) {
                Text(title).font(.system(size: 15, weight: .semibold)).foregroundStyle(Palette.ink)
                Text(note).font(.system(size: 12)).foregroundStyle(Palette.muted)
                    .lineLimit(2)
            }
            Spacer(minLength: 16)
            action()
        }
    }
}
