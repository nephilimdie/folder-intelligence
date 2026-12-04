import Foundation

/// The table of files found, built by the engine on their content: the columns that suit them
/// (an invoice's issuer and amount, a photo's camera, a recording's length), a short line about each
/// file, and the total when there are amounts.
struct FileTable: Decodable {
    struct Column: Decodable, Identifiable, Hashable {
        let key: String
        let label: String
        let numeric: Bool
        var id: String { key }
    }

    struct Row: Decodable {
        let path: String
        let about: String
        let cells: [String: String]
        let sort: [String: Double]
    }

    let layout: String
    let columns: [Column]
    let rows: [Row]
    let footer: [String: String]

    func row(_ path: String) -> Row? { rows.first { $0.path == path } }
}
