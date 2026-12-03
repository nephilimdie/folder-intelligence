import Foundation

/// What the engine does on its own while the Mac is free (reading files, faces, photo prints),
/// with real counts when it knows them.
struct BackgroundWork: Decodable, Equatable {
    let phase: String
    let label: String
    let done: Int?
    let total: Int?

    var fraction: Double? {
        guard let done, let total, total > 0 else { return nil }
        return min(1, Double(done) / Double(total))
    }

    /// "340 / 1.200" for the edge band and the menu.
    var count: String? {
        guard let done, let total, total > 0 else { return nil }
        return "\(done.formatted()) / \(total.formatted())"
    }
}
