import AppKit

/// A contact to link a recognised face to a real person: from the Mac's Contacts (`source` nil) or
/// imported from a file such as a Google Contacts export (`source` is the file's name).
struct ContactItem: Identifiable, Hashable {
    let id: String
    let name: String
    let image: NSImage?
    var source: String?
    /// Numbers and emails: they tell apart two people with the same name, and can be searched.
    var details: [String] = []

    static func == (a: ContactItem, b: ContactItem) -> Bool { a.id == b.id }
    func hash(into hasher: inout Hasher) { hasher.combine(id) }
}
