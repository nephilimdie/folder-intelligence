import Foundation

/// Where to put one file: the engine's proposals, best first.
struct FilePlacement: Decodable {
    let path: String
    let name: String
    let choices: [PlaceChoice]
}
