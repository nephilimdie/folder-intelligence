import Foundation

/// One contact of an imported file: added as new, or completing someone already on the Mac.
struct ImportStepItem: Decodable, Identifiable, Hashable {
    let card: BookCard
    let target: BookCard?
    let result: BookCard

    var id: String { card.id }
    var isNew: Bool { target == nil }
}
