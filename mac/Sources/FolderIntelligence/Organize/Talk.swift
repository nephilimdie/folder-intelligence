import Foundation

/// A saved conversation about tidying one folder: what you wrote, the AI's answers and its proposals.
struct Talk: Decodable, Identifiable {
    struct Message: Decodable, Hashable {
        let role: String
        let content: String
        let at: String
        let proposal: String?
        var fromUser: Bool { role == "user" }
    }

    struct Proposal: Decodable, Hashable, Identifiable {
        let id: String
        let at: String
        let note: String
        let reply: String
        let folders: [OrganizeProposal.Purpose]
        let applied: String?
        let moves: Int
        let files: [HistoryMove.Pair]?   // the files it moves (the first ones)
    }

    let id: String
    let root: String
    let started: String
    let updated: String
    let messages: [Message]
    let proposals: [Proposal]

    func proposal(_ id: String?) -> Proposal? { proposals.first { $0.id == id } }
}
