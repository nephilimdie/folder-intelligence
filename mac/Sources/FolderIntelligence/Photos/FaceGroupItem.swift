import Foundation

/// A face seen in several photos that has no name yet.
struct FaceGroupItem: Decodable, Identifiable, Hashable {
    let id: Int
    let photos: Int
    let kind: String
}
