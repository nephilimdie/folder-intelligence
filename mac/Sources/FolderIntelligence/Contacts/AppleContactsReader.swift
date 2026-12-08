import AppKit
import Contacts

/// The Mac's Contacts, read only and only after you allow it (macOS asks once). They include the
/// Google or Exchange accounts added in System Settings › Internet Accounts with Contacts turned on.
enum AppleContactsReader {
    /// nil when access is denied.
    static func read(_ done: @escaping ([ContactItem]?) -> Void) {
        let store = CNContactStore()
        store.requestAccess(for: .contacts) { granted, _ in
            guard granted else { return done(nil) }
            let keys = [CNContactGivenNameKey, CNContactFamilyNameKey, CNContactNicknameKey,
                        CNContactOrganizationNameKey, CNContactPhoneNumbersKey, CNContactEmailAddressesKey,
                        CNContactThumbnailImageDataKey] as [CNKeyDescriptor]
            var found: [ContactItem] = []
            try? store.enumerateContacts(with: CNContactFetchRequest(keysToFetch: keys)) { contact, _ in
                let full = [contact.givenName, contact.familyName].filter { !$0.isEmpty }.joined(separator: " ")
                let name = [full, contact.nickname, contact.organizationName].first { !$0.isEmpty } ?? ""
                guard !name.isEmpty else { return }   // only a number or an email: nothing to show
                found.append(ContactItem(id: contact.identifier, name: name,
                                         image: contact.thumbnailImageData.flatMap(NSImage.init(data:)),
                                         details: contact.phoneNumbers.map(\.value.stringValue)
                                             + contact.emailAddresses.map { $0.value as String }))
            }
            done(found)
        }
    }
}
