import SwiftUI

/// One contact: its photo from Contacts (or initials) and its name.
struct ContactRow: View {
    let contact: ContactItem

    var body: some View {
        HStack(spacing: 8) {
            ZStack {
                Circle().fill(Palette.chip)
                if let image = contact.image {
                    Image(nsImage: image).resizable().aspectRatio(contentMode: .fill)
                } else {
                    Text(initials).font(.system(size: 9, weight: .semibold)).foregroundStyle(Palette.muted)
                }
            }
            .frame(width: 22, height: 22)
            .clipShape(Circle())
            Text(contact.name).font(.system(size: 12.5)).foregroundStyle(Palette.ink).lineLimit(1)
            if let first = contact.details.first {   // tells apart two people with the same name
                Text(first).font(.system(size: 11)).foregroundStyle(Palette.muted).lineLimit(1)
            }
            Spacer(minLength: 0)
        }
        .contentShape(Rectangle())
    }

    private var initials: String {
        contact.name.split(separator: " ").prefix(2).compactMap(\.first).map(String.init).joined()
    }
}
