import SwiftUI

/// The top of a person's page: back, portrait, name, the contact link and the reference photo.
struct PersonHeader: View {
    @ObservedObject var store: PhotosStore
    let person: PersonItem

    @State private var choosingPhoto = false
    @State private var choosingContact = false

    var body: some View {
        HStack(spacing: 14) {
            Button { store.show(nil) } label: { Label(String(localized: "People"), systemImage: "chevron.left") }
                .buttonStyle(.borderless)
            PortraitView(store: store, person: person.id, size: 48)
            VStack(alignment: .leading, spacing: 2) {
                Text(person.name).font(.system(size: 15, weight: .semibold)).foregroundStyle(Palette.ink)
                HStack(spacing: 8) {
                    Text(String(localized: "\(person.photos) photos"))
                        .font(.system(size: 11.5, design: .monospaced))
                    if person.contact {
                        Label(String(localized: "In Contacts"), systemImage: "person.crop.circle.badge.checkmark")
                            .font(.system(size: 11.5))
                    }
                }
                .foregroundStyle(Palette.muted)
            }
            Spacer()
            Button(String(localized: "Change photo…")) { choosingPhoto = true }
                .popover(isPresented: $choosingPhoto) { FacePicker(store: store, person: person) }
            Button(person.contact ? String(localized: "Change contact…") : String(localized: "Link to a contact…")) {
                choosingContact = true
            }
            .popover(isPresented: $choosingContact) {
                ContactPicker(store: store, person: person) { choosingContact = false }
            }
        }
        .padding(.horizontal, 20)
        .padding(.vertical, 14)
    }
}
