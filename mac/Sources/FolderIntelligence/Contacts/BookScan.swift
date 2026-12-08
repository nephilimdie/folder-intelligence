import Foundation

/// What the engine found in the Mac's address book.
struct BookScan: Decodable {
    let available: Bool
    var total: Int = 0
    var duplicates: [DuplicateGroupItem] = []
    var fixes: [CardFixItem] = []
    var photos: [ContactPhotoProposal] = []
    var cards: [BookCard] = []

    enum CodingKeys: String, CodingKey { case available, total, duplicates, fixes, photos, cards }

    init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        available = try c.decode(Bool.self, forKey: .available)
        total = try c.decodeIfPresent(Int.self, forKey: .total) ?? 0
        duplicates = try c.decodeIfPresent([DuplicateGroupItem].self, forKey: .duplicates) ?? []
        fixes = try c.decodeIfPresent([CardFixItem].self, forKey: .fixes) ?? []
        photos = try c.decodeIfPresent([ContactPhotoProposal].self, forKey: .photos) ?? []
        cards = try c.decodeIfPresent([BookCard].self, forKey: .cards) ?? []
    }

    var toDo: Int { duplicates.count + fixes.count + photos.count }
}
