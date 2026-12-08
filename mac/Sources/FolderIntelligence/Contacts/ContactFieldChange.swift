import Foundation

/// One thing that changed in a contact, as History shows it: "Phone added: +39 333…".
struct ContactFieldChange: Decodable, Hashable {
    let field: String     // name, org, nickname, phone, email, photo, contact
    let op: String        // changed, added, removed, created, deleted, merged
    var old: String?
    var new: String?

    var text: String {
        switch (field, op) {
        case ("contact", "created"): return String(localized: "New contact")
        case ("contact", "deleted"): return String(localized: "Contact deleted")
        case ("contact", "merged"): return String(localized: "Merged into \(new ?? "")")
        case ("photo", "added"): return String(localized: "Photo added")
        case ("photo", "removed"): return String(localized: "Photo removed")
        case (_, "added"): return "\(label): " + String(localized: "added \(new ?? "")")
        case (_, "removed"): return "\(label): " + String(localized: "removed \(old ?? "")")
        default: return "\(label): \(old ?? "") → \(new ?? "")"
        }
    }

    private var label: String {
        switch field {
        case "name": String(localized: "Name")
        case "org": String(localized: "Company")
        case "nickname": String(localized: "Nickname")
        case "phone": String(localized: "Phone")
        case "email": String(localized: "Email")
        default: field
        }
    }
}
