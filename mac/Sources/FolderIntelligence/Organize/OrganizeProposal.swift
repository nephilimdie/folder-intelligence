import Foundation

/// The engine's proposal: how the folder is now, and where each file would go.
struct OrganizeProposal: Decodable {
    struct Before: Decodable, Hashable {
        let name: String
        let files: Int
        let folder: Bool
    }

    struct Move: Decodable, Hashable, Identifiable {
        let src: String
        let name: String
        let from: String
        var id: String { src }
    }

    /// A folder proposed by the AI, with what goes inside.
    struct Purpose: Decodable, Hashable {
        let name: String
        let purpose: String?
    }

    struct Destination: Decodable, Hashable, Identifiable {
        let folder: String
        let files: [Move]
        var id: String { folder }
    }

    let plan: String
    let root: String
    let method: String
    let files: Int
    let moves: Int
    let skipped: Int
    let before: [Before]
    let after: [Destination]
    let beforeTree: FolderNode
    let afterTree: DestinationNode
    let staying: Int            // files that stay where they are
    let reply: String?          // the AI's explanation, when the proposal is the AI's
    let folders: [Purpose]?
    let talk: String?           // the saved conversation it belongs to
    let proposalId: String?
    let gone: Int?              // reopened: files that are no longer where they were

    func purpose(of folder: String) -> String? {
        folders?.first { $0.name == folder }?.purpose
    }
}
