import Foundation

/// One line of the conversations list: which folder, when, how it started.
struct TalkSummary: Decodable, Identifiable, Hashable {
    let id: String
    let root: String
    let started: String
    let updated: String
    let first: String
    let messages: Int
    let proposals: Int

    var shortRoot: String { root.replacingOccurrences(of: NSHomeDirectory(), with: "~") }
    var date: Date? { TalkDate.parse(updated) }
}
