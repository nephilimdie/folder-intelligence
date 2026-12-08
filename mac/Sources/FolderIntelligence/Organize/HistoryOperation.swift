import Foundation

/// A change made to your files (tidy up, rename, duplicates to the Trash) or to your contacts, as
/// kept in the log.
struct HistoryOperation: Decodable, Identifiable, Hashable {
    let id: String
    let ts: String
    let kind: String
    let label: String
    let root: String
    let status: String
    let statusLabel: String
    let undoable: Bool
    let moved: Int
    let failed: Int
    let restored: Int

    var date: Date? {
        ISO8601DateFormatter().date(from: ts) ?? {
            let parser = DateFormatter()
            parser.locale = Locale(identifier: "en_US_POSIX")
            parser.dateFormat = "yyyy-MM-dd'T'HH:mm:ss"
            return parser.date(from: String(ts.prefix(19)))
        }()
    }

    /// A change to the Mac's Contacts (merge, fix, photo, import) rather than to files.
    var isContacts: Bool { kind.hasPrefix("contacts_") }

    var shortRoot: String {
        let home = NSHomeDirectory()
        return root.hasPrefix(home) ? "~" + root.dropFirst(home.count) : root
    }
}
