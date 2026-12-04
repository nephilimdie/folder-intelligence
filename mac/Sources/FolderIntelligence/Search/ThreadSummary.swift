import Foundation

/// An earlier search kept by the engine (encrypted): its title, the questions that refined it and
/// how many files the last one found.
struct ThreadSummary: Decodable, Identifiable, Hashable {
    let id: String
    let title: String
    let questions: [String]
    let total: Int?
    let updated: String

    var date: Date? { TalkDate.parse(updated) }
}
