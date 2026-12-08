import Foundation

/// One file moved by a change: where it was, where it went, whether it is back.
struct HistoryMove: Decodable, Hashable, Identifiable {
    let src: String
    let dst: String
    let restored: Bool
    /// For a contact: what changed, field by field.
    var changes: [ContactFieldChange]?
    var id: String { src + "→" + dst + "\(changes?.count ?? 0)" }

    /// A file a proposal would move: from where, to where.
    struct Pair: Decodable, Hashable, Identifiable {
        let src: String
        let dst: String
        var id: String { src }
    }
}
