import Foundation

/// Someone named in People and linked to a contact that has no photo: their face can become it.
struct ContactPhotoProposal: Decodable, Identifiable, Hashable {
    let person: Int
    let contact: String
    let name: String
    let photos: Int

    var id: Int { person }
}
