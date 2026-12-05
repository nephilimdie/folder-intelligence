import Foundation

/// Where to put one file: the engine's proposals, best first.
struct FilePlacement: Decodable {
    let path: String
    let name: String
    let choices: [PlaceChoice]
    /// The other sides of the same document (front/back, page 1/2), to put in the same place.
    let companions: [String]?
}
