import AppKit
import Contacts

/// The Mac's Contacts, read only and only after you allow it (macOS asks once). Used to suggest
/// names while you type "Who is it?" and to link a person to a real contact.
final class ContactsBook {
    private(set) var contacts: [ContactItem] = []
    private var loading = false

    /// Asks for access the first time, then reads names and photos in the background.
    func load(_ done: @escaping ([ContactItem]?) -> Void) {
        if !contacts.isEmpty { done(contacts); return }
        guard !loading else { return }
        loading = true
        let store = CNContactStore()
        store.requestAccess(for: .contacts) { [weak self] granted, _ in
            guard granted else {
                DispatchQueue.main.async { self?.loading = false; done(nil) }
                return
            }
            let found = Self.read(store)
            DispatchQueue.main.async {
                self?.contacts = found
                self?.loading = false
                done(found)
            }
        }
    }

    /// Contacts whose name contains every word typed, best matches first.
    func matches(_ text: String, limit: Int = 4) -> [ContactItem] {
        let words = Self.fold(text).split(separator: " ")
        guard !words.isEmpty else { return [] }
        return contacts
            .filter { contact in let name = Self.fold(contact.name); return words.allSatisfy { name.contains($0) } }
            .sorted { Self.fold($0.name).hasPrefix(words[0]) && !Self.fold($1.name).hasPrefix(words[0]) }
            .prefix(limit)
            .map { $0 }
    }

    private static func read(_ store: CNContactStore) -> [ContactItem] {
        let keys = [CNContactGivenNameKey, CNContactFamilyNameKey, CNContactNicknameKey,
                    CNContactThumbnailImageDataKey] as [CNKeyDescriptor]
        var found: [ContactItem] = []
        try? store.enumerateContacts(with: CNContactFetchRequest(keysToFetch: keys)) { contact, _ in
            let full = [contact.givenName, contact.familyName].filter { !$0.isEmpty }.joined(separator: " ")
            let name = full.isEmpty ? contact.nickname : full
            guard !name.isEmpty else { return }
            found.append(ContactItem(id: contact.identifier, name: name,
                                     image: contact.thumbnailImageData.flatMap(NSImage.init(data:))))
        }
        return found.sorted { $0.name.localizedStandardCompare($1.name) == .orderedAscending }
    }

    private static func fold(_ text: String) -> String {
        text.folding(options: [.caseInsensitive, .diacriticInsensitive], locale: nil)
    }
}
