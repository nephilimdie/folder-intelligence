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
}
