import SwiftUI

/// Link a person to a real contact of the Mac (or unlink it).
struct ContactPicker: View {
    @ObservedObject var store: PhotosStore
    let person: PersonItem
    let done: () -> Void

    @State private var search = ""

    private var shown: [ContactItem] {
        search.isEmpty ? store.contacts : store.contactsBook.matches(search, limit: 200)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(String(localized: "Link to a contact")).font(.system(size: 13, weight: .semibold))
            if store.contactsDenied {
                Text(String(localized: "Contacts access is off. Turn it on in System Settings › Privacy & Security › Contacts."))
                    .font(.system(size: 12)).foregroundStyle(Palette.muted)
                Button(String(localized: "Open System Settings")) {
                    NSWorkspace.shared.open(URL(string: "x-apple.systempreferences:com.apple.preference.security?Privacy_Contacts")!)
                }
            } else {
                TextField(String(localized: "Search name, number or email"), text: $search)
                    .textFieldStyle(.roundedBorder)
                ScrollView {
                    LazyVStack(alignment: .leading, spacing: 2) {   // every contact, not only the first ones
                        ForEach(shown) { contact in
                            Button {
                                store.link(person, to: contact)
                                done()
                            } label: { ContactRow(contact: contact).padding(.vertical, 3) }
                            .buttonStyle(.plain)
                        }
                    }
                }
                .frame(height: 260)
                Text(String(localized: "\(shown.count) contacts"))
                    .font(.system(size: 11)).monospacedDigit().foregroundStyle(Palette.muted)
                if person.contact {
                    Button(String(localized: "Unlink contact"), role: .destructive) {
                        store.link(person, to: nil)
                        done()
                    }
                }
            }
        }
        .padding(16)
        .frame(width: 320)
        .onAppear { store.loadContacts() }
    }
}
