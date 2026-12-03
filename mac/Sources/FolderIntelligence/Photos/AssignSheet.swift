import SwiftUI

/// "Someone else…": who the face in this photo really is, with your contacts suggested.
struct AssignSheet: View {
    @ObservedObject var store: PhotosStore
    let file: FileHit

    @State private var name = ""

    private var suggestions: [ContactItem] {
        name.count < 2 ? [] : store.contactsBook.matches(name, limit: 6)
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            HStack(spacing: 12) {
                ThumbnailView(url: file.url, size: CGSize(width: 160, height: 160), marks: file.faceRects)
                    .frame(width: 80, height: 80)
                Text(String(localized: "Who is it really?")).font(.system(size: 14, weight: .semibold))
            }
            TextField(String(localized: "Name"), text: $name)
                .textFieldStyle(.roundedBorder)
                .onSubmit { give(contact: suggestions.count == 1 ? suggestions[0] : nil) }
            ForEach(suggestions) { contact in
                Button { give(contact: contact) } label: { ContactRow(contact: contact) }
                    .buttonStyle(.plain)
            }
            HStack {
                Spacer()
                Button(String(localized: "Cancel")) { store.assigning = nil }
                    .keyboardShortcut(.cancelAction)
                Button(String(localized: "Move")) { give(contact: nil) }
                    .keyboardShortcut(.defaultAction)
                    .disabled(name.trimmingCharacters(in: .whitespaces).isEmpty)
            }
        }
        .padding(20)
        .frame(width: 360)
        .onAppear { store.loadContacts() }
    }

    private func give(contact: ContactItem?) {
        store.assign(file, name: name, contact: contact)
        store.assigning = nil
    }
}
