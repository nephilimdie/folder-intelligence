import Foundation

/// The same person saved more than once, and the one contact it would become.
struct DuplicateGroupItem: Decodable, Identifiable, Hashable {
    let key: String
    let reason: String          // "phone" | "email" | "name"
    let cards: [BookCard]
    let merged: BookCard

    var id: String { key }

    var why: String {
        switch reason {
        case "phone": String(localized: "Same number")
        case "email": String(localized: "Same email")
        default: String(localized: "Same name")
        }
    }
}
