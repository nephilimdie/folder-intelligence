import Foundation

/// A folder as it is now: its subfolders and files (the "Now" tree).
struct FolderNode: Decodable, Hashable, Identifiable {
    let name: String
    let path: String
    let count: Int
    let folders: [FolderNode]
    let files: [String]
    let more: Int

    var id: String { path }
}
