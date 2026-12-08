import Foundation

/// A proposed fix for one contact: as it is, as it would become (nil: to delete).
struct CardFixItem: Decodable, Identifiable, Hashable {
    let kind: String
    let id: String
    let before: BookCard
    let after: BookCard?

    var rowID: String { kind + id }
}
