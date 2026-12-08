import Foundation

/// A contact of the Mac's address book as the engine reads it: name, numbers, emails.
struct BookCard: Decodable, Hashable, Identifiable {
    let id: String
    let name: String
    let org: String
    let phones: [String]
    let emails: [String]
    let hasImage: Bool

    /// What tells this contact apart: its numbers and emails, or the company.
    var details: String {
        let parts = phones + emails
        return parts.isEmpty ? org : parts.joined(separator: " · ")
    }

    var shownName: String { name.isEmpty ? String(localized: "No name") : name }
}
