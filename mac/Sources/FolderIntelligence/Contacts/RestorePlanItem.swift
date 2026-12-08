import Foundation

/// What putting a copy back would do: contacts that come back, contacts set back as they were.
/// Contacts added after the copy stay: a restore deletes nobody.
struct RestorePlanItem: Decodable {
    let back: [BookCard]
    let changed: [RestoreChange]
    let addedSince: Int

    var isEmpty: Bool { back.isEmpty && changed.isEmpty }
}
