import Foundation

/// A contact that is still there but changed since a copy: as it is now → as it was then.
struct RestoreChange: Decodable, Identifiable, Hashable {
    let before: BookCard
    let after: BookCard

    var id: String { before.id }
}
