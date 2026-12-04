import Foundation

/// The engine's local times ("2026-12-04T12:16:49") as dates, and how to show them.
enum TalkDate {
    private static let parser: DateFormatter = {
        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.dateFormat = "yyyy-MM-dd'T'HH:mm:ss"
        return formatter
    }()

    static func parse(_ text: String) -> Date? { parser.date(from: text) }

    static func shown(_ text: String) -> String {
        parse(text)?.formatted(date: .abbreviated, time: .shortened) ?? text
    }
}
