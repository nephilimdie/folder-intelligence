import Foundation

/// A full copy of the address book, kept encrypted on this Mac.
struct BackupItem: Decodable, Identifiable, Hashable {
    let name: String
    let date: String
    let contacts: Int
    let size: Int

    var id: String { name }

    var day: String {
        let parser = DateFormatter()
        parser.locale = Locale(identifier: "en_US_POSIX")
        parser.dateFormat = "yyyy-MM-dd"
        guard let parsed = parser.date(from: date) else { return date }
        return parsed.formatted(date: .complete, time: .omitted)
    }
}
