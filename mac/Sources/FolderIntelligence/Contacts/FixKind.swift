import Foundation

/// The kinds of untidy contacts, in the order the page shows them, with their words.
enum FixKind: String, CaseIterable {
    case empty, noName = "no_name", garbled, spaces, caps, prefix

    var title: String {
        switch self {
        case .empty: String(localized: "Empty contacts")
        case .noName: String(localized: "Without a name")
        case .garbled: String(localized: "Names with garbled letters")
        case .spaces: String(localized: "Extra spaces in the name")
        case .caps: String(localized: "Names all in capitals or lowercase")
        case .prefix: String(localized: "Numbers without +39")
        }
    }

    var note: String {
        switch self {
        case .empty: String(localized: "No name, number or email: they serve no purpose.")
        case .noName: String(localized: "Only a number or an email. Give them a name in Contacts, or delete them.")
        case .garbled: String(localized: "Accented letters spoiled by an old import: ≈ûebnem becomes Şebnem.")
        case .spaces: String(localized: "Spaces before, after or doubled inside the name.")
        case .caps: String(localized: "MARIO ROSSI or mario rossi becomes Mario Rossi.")
        case .prefix: String(localized: "With the prefix they work from abroad and on WhatsApp, and doubles are found.")
        }
    }

    /// Fixing deletes the contact (empty, nameless) rather than changing it.
    var deletes: Bool { self == .empty || self == .noName }

    func actionTitle(_ count: Int) -> String {
        deletes ? String(localized: "Delete \(count)…") : String(localized: "Fix \(count)…")
    }
}
