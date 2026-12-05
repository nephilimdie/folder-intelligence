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

    /// The folder its other side just went to, first.
    static func together(with name: String, in folder: URL) -> PlaceChoice {
        PlaceChoice(folder: folder.path, display: folder.path.replacingOccurrences(of: NSHomeDirectory(), with: "~"),
                    reason: String(localized: "Together with \(name), which you put here."), new: false,
                    similar: 0, samples: [name], sameName: false)
    }
    var url: URL { URL(fileURLWithPath: folder, isDirectory: true) }
}
