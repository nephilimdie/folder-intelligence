import SwiftUI

/// "Who is it?" with your contacts suggested as you type; ↵ or a click gives the name.
struct NameField: View {
    @ObservedObject var store: PhotosStore
    let group: FaceGroupItem
    var width: CGFloat = 150

    @State private var name = ""
    @FocusState private var typing: Bool

    private var suggestions: [ContactItem] {
        name.count < 2 ? [] : store.contactsBook.matches(name)
    }

    var body: some View {
        VStack(spacing: 6) {
            TextField(String(localized: "Who is it?"), text: $name)
                .textFieldStyle(.roundedBorder)
                .multilineTextAlignment(.center)
                .frame(width: width)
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
                .frame(width: width + 20)
                .padding(4)
                .background(Palette.lifted, in: RoundedRectangle(cornerRadius: 8, style: .continuous))
                .overlay { RoundedRectangle(cornerRadius: 8, style: .continuous).strokeBorder(Palette.liftedEdge) }
            }
        }
    }
}
