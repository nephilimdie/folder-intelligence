import Foundation

/// Someone (or a pet) you have named: their portrait comes from the engine.
struct PersonItem: Decodable, Identifiable, Hashable {
    let id: Int
    let name: String
    let photos: Int
    let kind: String
    let contact: Bool
}
