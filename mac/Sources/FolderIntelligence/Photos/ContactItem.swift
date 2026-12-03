import AppKit

/// A contact from the Mac's Contacts, to link a recognised face to a real person.
struct ContactItem: Identifiable, Hashable {
    let id: String
    let name: String
    let image: NSImage?

    static func == (a: ContactItem, b: ContactItem) -> Bool { a.id == b.id }
    func hash(into hasher: inout Hasher) { hasher.combine(id) }
}
