import SwiftUI

/// A face without a name yet: its portrait, how many photos, and "Who is it?" right under it,
/// with your contacts suggested as you type.
struct GroupCard: View {
    @ObservedObject var store: PhotosStore
    let group: FaceGroupItem

    @State private var name = ""
    @FocusState private var typing: Bool

    private var suggestions: [ContactItem] {
        name.count < 2 ? [] : store.contactsBook.matches(name)
    }

    var body: some View {
        VStack(spacing: 8) {
            PortraitView(store: store, group: group.id, size: 92)
            Text(String(localized: "\(group.photos) photos"))
                .font(.system(size: 11.5, design: .monospaced))
                .foregroundStyle(Palette.muted)
            TextField(String(localized: "Who is it?"), text: $name)
                .textFieldStyle(.roundedBorder)
                .multilineTextAlignment(.center)
                .frame(width: 150)
                .focused($typing)
                .onChange(of: typing) { _, now in if now { store.loadContacts() } }
                .onSubmit { store.name(group, name, contact: suggestions.count == 1 ? suggestions[0] : nil) }
            if typing && !suggestions.isEmpty {
                VStack(alignment: .leading, spacing: 2) {
                    ForEach(suggestions) { contact in
                        Button { store.name(group, contact.name, contact: contact) } label: { ContactRow(contact: contact) }
                            .buttonStyle(.plain)
                            .padding(.horizontal, 6)
                            .padding(.vertical, 3)
                    }
                }
                .frame(width: 170)
                .padding(4)
                .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 8, style: .continuous))
                .overlay { RoundedRectangle(cornerRadius: 8, style: .continuous).strokeBorder(Palette.liftedEdge) }
            }
        }
        .padding(.vertical, 6)
    }
}
