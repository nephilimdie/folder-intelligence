import Foundation

/// A folder proposed for a new file, with why (the engine's `Placement`).
struct PlaceChoice: Decodable, Identifiable, Equatable {
    let folder: String
    let display: String
    let reason: String
    let new: Bool
    let similar: Int
    let samples: [String]
    let sameName: Bool

    var id: String { folder }
    var url: URL { URL(fileURLWithPath: folder, isDirectory: true) }
}
