import Foundation

/// A folder after the tidy-up: the subfolders it gets and the files that arrive (the "After" tree).
struct DestinationNode: Decodable, Hashable, Identifiable {
    let name: String
    let path: String
    let count: Int
    let new: Bool
    let folders: [DestinationNode]
    let files: [OrganizeProposal.Move]
    let more: Int

    var id: String { path }

    /// Every file arriving here or in a subfolder (ticking the folder ticks them all).
    var allSources: Set<String> {
        folders.reduce(into: Set(files.map(\.src))) { $0.formUnion($1.allSources) }
    }
}
